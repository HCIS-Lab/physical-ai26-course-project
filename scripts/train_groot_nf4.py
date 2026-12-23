"""Train GR00T N1.5 LoRA adapters with a frozen NF4 base using LeRobot."""

import argparse
from functools import partial
import math
import sys

import bitsandbytes as bnb
from lerobot.configs.policies import PreTrainedConfig
from lerobot.policies.groot.action_head.cross_attention_dit import TimestepEncoder
from lerobot.policies.groot.action_head.flow_matching_action_head import (
    CategorySpecificLinear,
)
from safetensors import safe_open
from safetensors.torch import save_file
import torch
from torch import nn


class LoRALinear(nn.Module):
    """Add a trainable low-rank residual to a frozen NF4 projection."""

    def __init__(self, base, rank=8):
        super().__init__()
        self.base = base
        device = base.weight.device
        self.down = nn.Linear(base.in_features, rank, bias=False, device=device)
        self.up = nn.Linear(rank, base.out_features, bias=False, device=device)
        nn.init.zeros_(self.up.weight)
        self.scale = 16 / rank

    def forward(self, inputs):
        base_output = self.base(inputs)
        update = self.up(self.down(inputs.to(self.down.weight.dtype)))
        return base_output + (update * self.scale).to(base_output.dtype)


class NF4CategoryLinear(nn.Module):
    """Keep each embodiment's projection separate and run only selected ones."""

    def __init__(self, original, convert):
        super().__init__()
        self.projections = nn.ModuleList(
            convert(weight.T, bias)
            for weight, bias in zip(original.W, original.b, strict=True)
        )

    def forward(self, inputs, category_ids):
        return torch.stack(
            [
                self.projections[category](sample)
                for sample, category in zip(
                    inputs, category_ids.tolist(), strict=True
                )
            ]
        )


def convert_projection(weight, bias, *, device, train_adapter):
    """Move just one projection to CUDA so the dense model stays on the CPU."""
    output_size, input_size = weight.shape
    layer = bnb.nn.Linear4bit(
        input_size,
        output_size,
        bias=bias is not None,
        quant_type="nf4",
        compute_dtype=torch.bfloat16,
    )
    layer.weight = bnb.nn.Params4bit(
        weight.detach().to(torch.bfloat16).contiguous(),
        requires_grad=False,
        quant_type="nf4",
    )
    if bias is not None:
        layer.bias = nn.Parameter(
            bias.detach().to(torch.bfloat16), requires_grad=False
        )
    layer = layer.to(device)
    return LoRALinear(layer) if train_adapter else layer


def replace_projections(
    module, device, *, train_adapters=False, lora_dit=False, prefix=""
):
    """Quantize dense projections, leaving embeddings and norms frozen."""
    count = 0
    for name, child in list(module.named_children()):
        # Attention pooling reads dense weights directly. The timestep
        # encoder uses its first weight's dtype to cast sample activations.
        if isinstance(child, (nn.MultiheadAttention, TimestepEncoder)):
            continue
        path = f"{prefix}.{name}" if prefix else name
        in_dit = path.partition(".")[0] == "model"
        train_adapter = train_adapters and (lora_dit or not in_dit)
        convert = partial(
            convert_projection, device=device, train_adapter=train_adapter
        )
        if isinstance(child, CategorySpecificLinear):
            setattr(module, name, NF4CategoryLinear(child, convert))
            count += child.num_categories
        elif isinstance(child, nn.Linear):
            setattr(module, name, convert(child.weight, child.bias))
            count += 1
        else:
            count += replace_projections(
                child,
                device,
                train_adapters=train_adapters,
                lora_dit=lora_dit,
                prefix=path,
            )
    return count


def configure_nf4_policy(policy, device, *, lora_dit):
    """Apply the same NF4 projections and LoRA layout for training and rollout."""
    policy.requires_grad_(False)
    model = policy._groot_model
    counts = {
        "backbone": replace_projections(model.backbone, device),
        "action_head": replace_projections(
            model.action_head,
            device,
            train_adapters=True,
            lora_dit=lora_dit,
        ),
    }
    eagle = model.backbone.eagle_model
    text_embedding = eagle.language_model.get_input_embeddings()

    def align_image_embeddings(_module, _inputs, output):
        # Eagle inserts image features into the text tensor in place.
        return output.to(text_embedding.weight.dtype)

    eagle.mlp1.register_forward_hook(align_image_embeddings)
    policy.to(device)
    return counts


def load_nf4_policy(policy_class, checkpoint, device):
    """Rebuild the CUDA NF4 base and restore every saved LoRA parameter."""
    if torch.device(device).type != "cuda":
        raise ValueError("GR00T NF4 LoRA rollout requires a CUDA device.")

    config = PreTrainedConfig.from_pretrained(
        checkpoint, local_files_only=True
    )
    config.device = "cpu"
    with safe_open(checkpoint / "adapter_model.safetensors", framework="pt") as adapters:
        metadata = adapters.metadata() or {}
        if (
            metadata.get("quantization") != "nf4"
            or metadata.get("rank") != "8"
            or metadata.get("alpha") != "16"
            or metadata.get("lora_dit") not in ("true", "false")
            or metadata.get("base_model_path") != str(config.base_model_path)
        ):
            raise ValueError(f"Unsupported GR00T NF4 adapter metadata in {checkpoint}")

        policy = policy_class(config)
        configure_nf4_policy(
            policy, device, lora_dit=metadata["lora_dit"] == "true"
        )
        parameters = {
            name: param for name, param in policy.named_parameters() if param.requires_grad
        }
        if not parameters or parameters.keys() != set(adapters.keys()):
            raise ValueError(f"GR00T NF4 adapter keys do not match the model in {checkpoint}")
        with torch.no_grad():
            for name, param in parameters.items():
                tensor = adapters.get_tensor(name)
                if tensor.shape != param.shape:
                    raise ValueError(f"Incorrect shape for GR00T NF4 adapter {name}")
                param.copy_(tensor)

    config.device = device
    return policy.requires_grad_(False)


def train():
    """Reuse LeRobot's data pipeline and save only the trainable adapters."""
    from lerobot.scripts import lerobot_train

    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--lora-dit", action="store_true")
    parser.add_argument("--steps", type=int, default=1)
    options, trainer_args = parser.parse_known_args()
    if options.steps < 1:
        parser.error("--steps must be at least 1")
    make_policy = lerobot_train.make_policy
    update_policy = lerobot_train.update_policy
    step_verified = False

    def make_nf4_policy(*, cfg, **kwargs):
        if cfg.type != "groot" or torch.device(cfg.device).type != "cuda":
            raise ValueError("NF4 LoRA training requires a GR00T policy on CUDA.")
        if cfg.pretrained_path:
            raise ValueError("Use the GR00T base model path for NF4 LoRA training.")
        device = cfg.device
        cfg.device = "cpu"
        try:
            policy = make_policy(cfg=cfg, **kwargs)
        finally:
            cfg.device = device

        counts = configure_nf4_policy(policy, device, lora_dit=options.lora_dit)
        trainable = sum(p.numel() for p in policy.parameters() if p.requires_grad)
        if not trainable or not all(counts.values()):
            raise RuntimeError("Expected NF4 projections and action-head adapters.")

        def save_adapters(save_directory):
            policy.config._save_pretrained(save_directory)
            tensors = {
                name: param.detach().cpu()
                for name, param in policy.named_parameters()
                if param.requires_grad
            }
            save_file(
                tensors,
                save_directory / "adapter_model.safetensors",
                metadata={
                    "base_model_path": str(cfg.base_model_path),
                    "quantization": "nf4",
                    "rank": "8",
                    "alpha": "16",
                    "lora_dit": str(options.lora_dit).lower(),
                },
            )

        policy._save_pretrained = save_adapters
        print(
            f"NF4 projections={counts}; LoRA DiT={options.lora_dit}; "
            f"trainable adapter parameters={trainable}"
        )
        return policy

    def verify_update(tracker, policy, *args, **kwargs):
        nonlocal step_verified
        metrics, info = update_policy(tracker, policy, *args, **kwargs)
        if not (
            math.isfinite(metrics.loss.val) and math.isfinite(metrics.grad_norm.val)
        ):
            raise RuntimeError("NF4 training produced a non-finite update.")
        if not step_verified:
            # The first update must change an initially zero up projection in
            # each trainable group. Inactive embodiments receive no gradients.
            updated_groups = {
                ".action_head.model." in name
                for name, child in policy.named_modules()
                if isinstance(child, LoRALinear)
                and torch.count_nonzero(child.up.weight.detach()).item()
            }
            expected_groups = {False, True} if options.lora_dit else {False}
            if updated_groups != expected_groups:
                raise RuntimeError("An enabled LoRA group did not update.")
            step_verified = True
            print("Verified first optimizer step for all enabled LoRA groups.")
        return metrics, info

    fixed_options = (
        f"--steps={options.steps}",
        "--batch_size=1",
        "--policy.tune_llm=false",
        "--policy.tune_visual=false",
        "--policy.tune_projector=false",
        "--policy.tune_diffusion_model=false",
        "--policy.push_to_hub=false",
    )
    if options.steps == 1:
        fixed_options += ("--save_checkpoint=false",)
    sys.argv[1:] = [*trainer_args, *fixed_options]
    torch.cuda.reset_peak_memory_stats()
    lerobot_train.make_policy = make_nf4_policy
    lerobot_train.update_policy = verify_update
    try:
        lerobot_train.main()
        if not step_verified:
            raise RuntimeError("Training exited before the optimizer step was verified.")
    finally:
        lerobot_train.make_policy = make_policy
        lerobot_train.update_policy = update_policy
        print(
            f"PyTorch CUDA peak allocated: {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB; "
            f"peak reserved: {torch.cuda.max_memory_reserved() / 2**30:.2f} GiB",
            flush=True,
        )


if __name__ == "__main__":
    train()
