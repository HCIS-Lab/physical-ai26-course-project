# Course Project: Robot Learning from Evaluation Feedback (spec)

Source: `team_docs/Course_Project_Robot_Learning_from_Evaluation_Feedback.pdf` (23 pages). Converted from the PDF text layer with `pdftotext -layout`; page order and wording are unchanged.

Page numbers below are 1-indexed and match the PDF viewer.

## Page 1

![Figure 1: overview of the three predefined manipulation tasks](../Assets/course-project-spec/fig-01-three-tasks-overview.png)

*Figure 1: overview of the three predefined manipulation tasks* (1751x1047 px)

 Course Project: Robot Learning from Evaluation Feedback
                             Human-centered Intelligent System Lab
                            National Yang Ming Chiao Tung University

                                               Fall 2026

      Figure 1: Overview of the three predefined robot manipulation tasks used in this repository.

1 Introduction
    Traditional robot manipulation systems often rely on manually designed control strategies and pre-
defined action sequences. While these approaches can be effective in structured environments, adapting
them to different objects, environments, or task conditions may require substantial manual effort. Robot
learning offers an alternative by enabling robots to acquire behaviors through learning rather than rely-
ing entirely on manually specified procedures. In particular, imitation learning allows robots to learn
manipulation policies from demonstrations.
    However, developing a reliable robot learning system requires more than training a policy. Policy
performance depends on factors such as the quality, diversity, and coverage of training data, as well as
the choice of learning methods and system configurations. A policy that performs well under familiar
conditions may struggle when encountering variations not adequately represented in its training data.
Systematic evaluation is therefore essential for understanding policy performance, identifying limitations,
and guiding further improvements.
    This course project, Robot Learning from Evaluation Feedback, introduces students to an end-
to-end process of building and evaluating a robot learning system. Using a simulated NYCU AI &
Interaction Specialty Classroom built with NVIDIA Isaac Sim [1] and Isaac Lab [2] (Figure 1), students

                                                    1

## Page 2

will collect demonstrations, train imitation-learning policies, and evaluate their performance on prede-
fined pick-and-place tasks. Students will also use ontology-based data verification to assess whether their
demonstrations adequately cover the expected task conditions, helping identify potential gaps in the train-
ing data. Through systematic experiments and failure analysis, students will investigate potential causes
of poor performance and explore evidence-based approaches to improving their robot learning systems.
    After completing the project, students should be able to:
1. Understand and carry out an end-to-end robot learning pipeline, from data collection and policy
   training to evaluation and iterative improvement.
2. Investigate how demonstration quality, diversity, and task conditions affect policy performance and
   generalization through systematic experiments and data verification.
3. Analyze policy failures, identify potential causes, and propose evidence-based improvements to the
   robot learning system.

2 Project Structure
    This course project consists of two levels: a mandatory Entry Level and an optional Advanced
Level. All students across partner institutions are required to complete the Entry Level, which focuses
on developing and evaluating an end-to-end robot learning pipeline using predefined manipulation tasks
and a shared evaluation framework. The Advanced Level extends this experience by allowing students to
define their own manipulation tasks, configure simulation environments, and design appropriate evalua-
tion metrics. Each partner institution determines whether to offer the Advanced Level based on its course
arrangements and available computational resources. Students should refer to announcements from their
own institution for further details.

2.1 Entry Level
    Entry Level standardized setup provides students with hands-on experience in the end-to-end devel-
opment of Physical AI systems, with an emphasis on the perception-action loop, policy learning, and
systematic evaluation. Within the predefined task settings and evaluation framework, each group has the
flexibility to explore and modify the following aspects:
 • Training Data: Data collection methods, environment configs, and dataset size.
 • Policy Design and Deployment: Policy architectures, training configs, and rollout parameters.

Provided Resources. The following resources are provided to support students in completing the Entry
Level project:
 • A base simulation environment built on NVIDIA Isaac Sim [1].
 • Three predefined pick-and-place tasks (Cup Stacking, Cutlery Arrangement, and Toy Blocks Collec-
   tion), each provided as a ready-to-use simulation environment with its scene, objects, randomized
   object start positions, success check, and evaluation configuration (Section 3.2).
 • Two data-collection tools: a scripted state machine for each task and keyboard teleoperation (Sec-
   tion 5.4).
 • Reference policies and learning tools from the LeRobot ecosystem [3].
 • Standardized evaluation protocols and metrics, such as task success rate.

Requirements.
1. Select one of the three predefined tasks. Students should refer to announcements from their own
   institution for task selection.
2. Configure the provided environment and collect demonstrations for the selected task.

                                                    2

## Page 3

3. Train and evaluate their policy using the provided tools and evaluation framework.
4. Verify the collected dataset with at least one of the three generalization axes (Section 3.5) and ex-
   plaining in the report how the requirement was chosen.

Leaderboard. Whether a leaderboard is offered is decided by each institution. When available, groups
working on the same task are ranked based on the performance of their policies. The final ranking is
based on evaluations using a separate, private test configuration that follows the default rollout contract
(Section 5.7), allowing policies to be assessed on unseen scenarios and ensuring a fair comparison.

2.2 Advanced Level
   Compared with the Entry Level, each group has greater flexibility to explore and design the following
aspects:
 • Task Definition and Environment Design: Task objectives, scenes, and success criteria.
 • Training Data: Data collection methods, dataset size, number of cameras, and camera viewpoints.
 • Policy Design and Deployment: Policy architectures, training configs, and rollout parameters.
 • Evaluation Design: Evaluation protocols and performance metrics.
    Beyond system implementation, students are expected to demonstrate originality in task formulation
and system development, justify their design choices, and systematically evaluate their systems. Students
are also encouraged to analyze failure cases, identify potential improvements, and consider the challenges
of real-world deployment.

Resources. Students may draw on publicly available resources, including 3D assets and related imple-
mentations from X-Humanoid [4], Synthesis [5], and the USD Assets Working Group [6] to support their
project extensions. All Advanced Level work must be conducted in simulation, and students must
complete the Entry Level before proceeding to the Advanced Level.

Requirements.
1. Define an original task with clearly specified objectives, success criteria, and evaluation conditions.
2. Implement the corresponding simulation environment, including the objects, initial conditions, and
   task-specific success checks.
3. Adapt the robot learning pipeline to the newly defined task.
4. Extend the provided ontology-based data verification tools to support the newly defined task and
   verify the collected dataset.
5. Provide complete source code with clear documentation and setup instructions, along with a detailed
   evaluation protocol specifying random seeds, dataset splits, and other relevant experimental settings.
6. Provide a reproducibility checklist detailing the procedures required to independently reproduce the
   experiments and verify the reported results.

3 Workflow
    The workflow of this course project consists of four main stages: task configuration, data collection,
policy training and evaluation, and data verification. Figure 2 illustrates the overall workflow and the
relationships between these stages.
    Data verification supports both pre-training dataset assessment and post-evaluation failure analysis.
Evaluation and verification results inform subsequent design decisions, enabling an iterative process of
system development, evaluation, and refinement.

                                                    3

## Page 4

![Figure 2: robot learning workflow and its feedback loop](../Assets/course-project-spec/fig-02-workflow.png)

*Figure 2: robot learning workflow and its feedback loop* (1688x447 px)

Figure 2: Overview of the robot learning workflow, illustrating the iterative feedback loop between data
collection, policy training, policy evaluation, and data verification for continuous dataset improvement.

3.1 Software Frameworks
    This course project integrates several open-source software frameworks to support robot simulation,
data collection, policy training, and evaluation.

Isaac Sim. NVIDIA Isaac Sim [1] is a high-fidelity robotics simulation platform built on NVIDIA
Omniverse [7]. It integrates GPU-accelerated PhysX physics simulation, RTX-based rendering, sensor
simulation, and Universal Scene Description (USD), enabling realistic modeling of robot dynamics, envi-
ronments, and sensors. In this project, Isaac Sim renders the simulated NYCU AI & Interaction Specialty
Classroom (Figure 1) and simulates the Franka robot and the task objects.

Isaac Lab. Isaac Lab [2], [8] is a modular robot learning framework built on NVIDIA Isaac Sim. It
offers standardized interfaces for defining observations, actions, and managing simulation environments.
An environment is configured through a collection of manager configurations that specify the scene
(including the robot, cameras, and objects), observation and action spaces, events (e.g., randomization
during reset), termination conditions, and data recorders.

LeIsaac. LeIsaac [9] builds on Isaac Lab and integrates with the LeRobot ecosystem [3]. It supports
teleoperation, automated data collection through state-machine-based scripted policies, and conversion
of HDF5 data into the LeRobot dataset format [10]. This integration enables students to train or fine-
tune and deploy various robot learning policies, including Diffusion Policy [11], Action Chunking Trans-
former (ACT) [12], and NVIDIA Isaac GR00T [13], among others.

Repository Packages. Built on top of Isaac Lab and using LeIsaac as a dependency, the course project
repository provides a scripted state machine for each predefined task and keyboard teleoperation for data
collection, both recording through the repository’s extension of LeIsaac’s data recorder. This recorder
captures object positions, lighting, object colors, and the task text of each episode for dataset coverage
verification. The repository also provides tools for policy rollout, performance evaluation, and data veri-
fication.

3.2 Task Configuration
    A task configuration defines the manipulation objective, the simulation environment, the robot and
task objects, the initial conditions, and the success criterion. For the Entry Level, three predefined pick-
and-place tasks are provided: Cup Stacking, Cutlery Arrangement, and Toy Blocks Collection (Figure 1).
Each task randomizes the object positions, the scene lighting, and the wording of the task text at every
reset. Section 5.3 lists the objects, task texts, and success criteria of each task. Students at the Advanced
Level may use the three tasks as examples and starting points for their own tasks.

                                                     4

## Page 5

3.3 Data Collection
    Data collection is a critical foundation of imitation learning [14], because the collected demonstra-
tions are the only examples from which the policy learns. Two common approaches can be used to collect
demonstrations:
 • Teleoperation: A human operator remotely controls the robot to demonstrate how a task should be
   performed. This provides flexible and natural demonstrations but requires significant human effort
   [15].
 • Scripted Methods: Demonstrations are generated automatically using predefined procedures, such
   as state machines [16] or motion planners [17]. These approaches can improve scalability and reduce
   human effort, but may produce less behavioral diversity.
   How many episodes to collect, and which conditions they must cover (Section 3.5), is a decision that
each group makes and justifies. Section 5.4 describes the provided collection methods and the recorder.

3.4 Policy Training and Evaluation
    Using the dataset collected in the previous step, students train policies to map observations to robot
actions. This repository leverages a suite of robot learning algorithms provided by the LeRobot ecosys-
tem [18]. Several state-of-the-art approaches for imitation learning and visuomotor robot control are
recommended as starting points, including Diffusion Policy [11], ACT [12], and GR00T [13]. Given
visual observations and robot states, the policy learns to predict action sequences (i.e., robot trajectories).
Students are encouraged to:
 • Explore alternative policy architectures within or beyond the provided framework.
 • Tune training strategies (e.g., data augmentation, normalization, horizon length, etc.) and analyze
   the relationship between dataset quality and policy performance.
This step emphasizes learning-based control, bridging perception and action through a scalable policy
learning framework.
    After training, the learned policy is executed in the simulator. It receives observations from the
simulated environment and predicts actions to control the robot at each simulation step. The resulting
execution is recorded and used to evaluate the policy’s task performance and generalization ability under
different initial conditions. This provides a way to assess whether the learned policy can successfully
perform the task beyond the training demonstrations.
    Section 5.7 lists the inputs that rollout feeds to the policy and the output that it expects, and Sec-
tions 5.6 and 5.7 describe the t raining and rollout commands.

3.5 Data Verification
    Robot learning is highly sensitive to dataset quality, and extensive research has demonstrated its crit-
ical role in building robust and generalizable systems. For example, Data Quality in Imitation Learning
demonstrates the importance of data diversity [19]. RINSE [20] and PSD [21] analyze robot trajecto-
ries in the frequency domain and identify factors that influence policy success rates. More recent works,
such as Robot Data Curation with Mutual Information Estimators [22] and DataMiL [23], quantify data
diversity and quality to identify the most informative demonstrations.
    Beyond measuring data quality, an important direction is to understand how robot datasets can be
systematically structured to improve policy generalization. For example, Towards Generalizable Robotic
Data Flywheel: High-Dimensional Factorization and Composition [24] proposes F-ACIL, a factor-aware
compositional iterative learning framework that decomposes robotic data into structured dimensions, in-
cluding object, action, and environment factors. It further introduces factor-wise data collection and
iterative training to improve compositional generalization while reducing the need for extensive demon-
strations. This work highlights the potential of explicitly identifying and organizing data factors, rather
than treating demonstrations as an undifferentiated collection.

                                                      5

## Page 6

![Figure 3: STAR-Gen taxonomy for evaluating generalist robot manipulation policies](../Assets/course-project-spec/fig-03-star-gen-taxonomy.png)

*Figure 3: STAR-Gen taxonomy for evaluating generalist robot manipulation policies* (1618x938 px)

    Motivated by these works, the course project draws inspiration from STAR-Gen (A Taxonomy for
Evaluating Generalist Robot Manipulation Policies) [25], which organizes the conditions under which
manipulation policies should generalize, including object position, lighting, viewpoint, and object ap-
pearance (Figure 3). While F-ACIL motivates the perspective of factorizing robot data into structured
dimensions, STAR-Gen provides a reference for identifying relevant factors that may affect policy gener-
alization. In this project, three factors from the STAR-Gen taxonomy are selected and used as predefined
dimensions for verification of robot data and policy behavior. Rather than attempting to comprehen-
sively evaluate the taxonomy or reproduce the full methodologies of these works, the project provides
students with hands-on experience in examining how selected data factors relate to policy performance
and generalization.

Figure 3: STAR-Gen taxonomy for evaluating generalist robot manipulation policies. Reproduced from
[25].

    The repository checks three axes, each with one factor: Object Poses (VB-POSE; the initial object
positions), Image Augmentations (V-AUG; the lighting), and Object Properties (S-PROP; referring to
objects by color in the task text). Each group states its requirement for every axis it checks in a spec file.

Object Position Coverage. As an example, consider the Object Poses axis, which focuses on the initial
positions of task-relevant objects. Object positions are randomized on every reset in all three tasks, and
the evaluation episodes also start from randomized positions within an area of the table. Object rotation
is kept fixed: a random start rotation can leave an object tipped over or make it fall off the table, so the
environment has to reset and try again, which wastes simulation time and compute.
    If a part of that region has few or no demonstrations, the policy has little to imitate there. The check
divides an area of the table into a grid of cells, counts the episodes whose initial object position falls in
each cell, and reports the cells with fewer episodes than required. The area, the cell numbers, and the
minimum number of episodes per cell are chosen by each group because they depend on the task, the
evaluation conditions, and the collection budget.
    The check is built from five knowledge-representation tools:
 • Ontology. An ontology [26] provides a formal representation of knowledge in a specific domain by
   defining its shared concepts and the relationships among them. In this repository, the ontology de-
   scribes the concepts relevant to dataset coverage verification, including generalization axes, datasets,
   episodes, task objects, factor values such as initial object positions, and coverage requirements.

                                                      6

## Page 7

 • Web Ontology Language (OWL). OWL [27] is a standard language for representing ontologies. It
   provides formal semantics based on Description Logic (DL), allowing domain knowledge and con-
   straints to be expressed in a machine-interpretable form.
 • RDF knowledge graph in Turtle. The recorded dataset, the group’s coverage requirement, each
   rollout, and every verification result are expressed as Resource Description Framework (RDF) facts
   over this vocabulary and kept in one verification store per dataset, a directory of Turtle files [28] and
   coverage figures. The requirement itself is written as a small Turtle file and attached to the store.
 • SHACL validation. Shapes Constraint Language (SHACL) shapes [29] turn the requirement into ex-
   ecutable constraints: they compare factor values (for example positions) against the required bounds,
   count episodes per cell, and report violations. This step is needed because Description Logic alone
   does not perform numeric interval comparison or counting.
 • SPARQL queries. The store records what was recorded, what was required, and what verification
   found, so students can ask their own questions of it with SPARQL instead of relying only on the
   printed report.
    Coverage is a diagnostic, not a proof of the cause of a failure. An uncovered evaluation region is
evidence of a possible gap in the data distribution, while complete coverage does not guarantee that a
policy will succeed. Failures should be treated as feedback: inspected in detail, tested with experiments,
and used to refine the collection. Section 5.5 describes how to run the check.

4 Setup
    This course project supports two setup options: running the environment locally on your own machine
or using a GPU instance provided by GlowsAI. Choose the option that best fits your available computing
resources and workflow.

4.1 Required Resources
   If you choose not to use GlowsAI and prefer to run the project on your own computer or workstation,
make sure your machine meets the following requirements before proceeding with the installation.
 • a Linux x86_64 machine with an NVIDIA RTX GPU with at least 16 GB of memory and driver
   570 or newer. Recording and rollout render camera images, which requires a GPU with RT cores
   (GeForce RTX, RTX A/Ada/PRO, L40S). Data-center GPUs without RT cores (A100, H100, V100)
   can be used for training only;
 • Ubuntu 22.04 or newer (the Isaac Sim packages need glibc 2.35 or newer), about 40 GB of free disk
   space for the simulator environment, and a desktop session for the Isaac Sim window;
 • Python 3.11 and uv (the Python version is pinned in .python-version);
 • Git with submodule support;
 • ffmpeg (sudo apt-get install -y ffmpeg), which video decoding in training and in the
   dataset viewer needs, and the build tools cmake, gcc, and make;
 • a Hugging Face [30] account and access token, for transferring datasets and checkpoints;
 • a Weights & Biases [31] account, for monitoring training;
 • optionally, Docker and the NVIDIA Container Toolkit, only for the container alternative to the host
   simulator installation (Section 4.4).
   Before proceeding, verify that the required tools are available:
uv --version
make --version
nvidia-smi

                                                    7

## Page 8

4.2 GlowsAI
   If you prefer to use GlowsAI instead of setting up the environment on your own machine, follow the
GlowsAI setup guide (https://docs.google.com/presentation/d/1xPHm3gNNvLbX7aOWnY_x
W5dfVLEa9XiBuskMbRsgxI8/edit?usp=sharing) to create a GPU instance.

4.3 Fork and Clone the Repository
    You do not have write access to the course project repository (https://github.com/HCIS-l
ab/physical-ai26-course-project). Each group therefore works in its own fork, a copy of the
repository under a group member’s GitHub account. Your changes (state-machine and task configuration
changes, filled-in specs) are committed and pushed to the fork, so they are kept and shared within the
group. A plain clone of the course repository would leave all changes on one machine.

   Never push to the course repository (HCIS-lab/physical-ai26-course-project). Push
   only to your fork (origin). The remote named upstream is read-only for you: use it only to fetch
   course updates.

1. One group member opens the course repository on GitHub, clicks Fork, and creates the fork under
   their own account. The other members are added as collaborators (fork Settings → Collaborators).
2. Every member clones the fork, not the course repository, and adds the course repository as upstream:

git clone https://github.com/<github-user>/physical-ai26-course-project   # your fork
cd physical-ai26-course-project
git remote add upstream https://github.com/HCIS-lab/physical-ai26-course-project
git remote -v    # origin = your fork (push here), upstream = course repository (fetch
     only)

   Commit and push your work to the fork:
git add <files>
git commit -m "<message>"
git push origin main      # always origin, never upstream

   When the course repository is updated (fixes, new evaluation files), merge the updates into your fork.
Conflicts appear only where your group changed the same lines as the update.
git fetch upstream
git merge upstream/main
git push origin main

   Datasets, checkpoints, and training outputs (datasets/, checkpoints/, outputs/) are ignored
by Git. They are shared through the Hugging Face Hub (Section 4.5), not through the fork.

4.4 Environment Setup
    Before installing or launching the general environment, make sure that no other Conda environment
is active. If your terminal prompt shows an environment name such as (env_isaaclab), run conda d
eactivate first to avoid potential conflicts caused by inherited environment variables and Python paths.
    On the host, in the cloned fork:
# Run `conda deactivate` first if a Conda environment (e.g., env_isaaclab) is active
make install-gen    # once; creates the general environment .venv for training and
    verification
make launch-gen     # opens a shell with .venv active (lerobot-train, hf, ...
    available)
hf auth login       # paste your Hugging Face access token

                                                   8

## Page 9

wandb login         # paste your Weights & Biases API key
export HF_USER=<your-huggingface-username>

     After running make launch-gen, the shell prompt should show (general). If multiple environ-
ment names appear in the prompt, such as (env_isaaclab)(general), run conda deactivate to
leave the Conda environment. Make sure that only the intended (general) environment is active before
proceeding.
     make install-gen stops with the install command if uv or ffmpeg is missing. The prompt of the
shell starts with (general); exit leaves it. Set HF_USER again in every new terminal.
     The simulator (Isaac Sim 5.1.0, Isaac Lab, LeIsaac, and LeRobot) is installed into its own envi-
ronment, .venv-sim, separate from the general environment .venv, because Isaac Sim needs older
package versions (NumPy 1.26, PyTorch 2.7) than training and verification. Install it once on the host
(this downloads about 20 GB) and open a simulator shell.
# Run `conda deactivate` first if a Conda environment is active
make install-sim    # once; downloads about 20 GB, takes a while
make launch-sim     # opens a shell with .venv-sim active, in the repository root

    The prompt of the simulator shell starts with (simulator); type exit to leave it. In an existing
terminal, source scripts/sim_env.sh does the same. Collect data and rollout run in this shell
and the recorded dataset appears in datasets/<HF_USER>/<name>. Run hf auth login and set
<HF_USER> in it as well if you transfer data from it. The first start of Isaac Sim compiles shaders and
takes several minutes, and its window opens on the display in DISPLAY, so start the shell from a terminal
on the machine’s desktop; commands with --headless run without a window. Training and verification
commands (uv run ..., lerobot-train) run in the general shell, not in the simulator shell.

Alternative: Isaac Lab container. If the host installation is not possible, build and enter the Isaac Lab
container instead. Choose the target that matches your machine; the first build takes a while:
make launch-isaaclab                      # local machine
make launch-isaaclab-glowsai-4090         # RTX 4090
make launch-isaaclab-glowsai-l40s         # L40S

    The command drops you into a shell inside the container, with the repository mounted at /workspa
ce/physicalai. All commands in this document work the same in this shell. Run make check-i
saaclab-gpu if Isaac Sim cannot find the GPU, and make fix-perms to give files that the container
wrote under datasets/ and outputs/ back to your host user. Run make test on the host to confirm
that the Python environment works.

4.5 Hugging Face Upload and Download
    Before uploading or downloading, make sure that you are logged in:
hf auth login        # log in if needed
hf auth whoami       # shows the logged-in user

    Upload a dataset (on the host, recorded datasets are under datasets/) or a trained checkpoint:
hf upload <HF_USER>/<repo_name> datasets/<HF_USER>/<repo_name> --repo-type dataset
hf upload <HF_USER>/<policy_name> <output_dir>/checkpoints/last/pretrained_model --
    repo-type model

    Download a dataset or a checkpoint:
hf download <HF_USER>/<repo_name> --repo-type dataset --local-dir datasets/<HF_USER>/<
    repo_name>
hf download <HF_USER>/<policy_name> --repo-type model --local-dir checkpoints/<
    policy_name>

                                                   9

## Page 10

   Add --revision <branch, tag, or commit> to download a specific version. Record the
commit hash of every dataset and checkpoint that you report, so that your results can be reproduced.

5 Implementation Details
   This section guides students through using the repository after covering the concepts in Section 3
and the setup in Section 4. Guides with more detail are in docs/.

5.1 Execution Environments
   The repository uses two independent Python environments on the same machine (Section 4.4).

 Stage                                 Environment                      Reason
 Data collection, policy rollout       Simulator shell (.venv-sim)      Both stages need Isaac Sim.
                                       or the isaaclab container
 Policy training                       General environment (.venv)      The simulator is not needed.
 Data verification                     General environment (.venv)      It only reads files and does not
                                                                        require the simulator.

5.2 Repository Overview

 Path                                   Content
 packages/simulator/src/simul           Shared task template: Franka robot, front and wrist cameras,
 ator/tasks/template/single_a           observations, action space, and the LeRobot frame builder.
 rm_franka_cfg.py
 packages/simulator/src/simul           One directory per task. <task>_env_cfg.py defines the
 ator/tasks/<task>/                     scene, objects, randomization events, and success
                                        termination term; __init__.py registers the Gym ID.
 packages/simulator/src/simul           One scripted state machine per task.
 ator/datagen/state_machine/
 packages/simulator/src/simul           Keyboard device for teleoperation.
 ator/devices/
 packages/simulator/src/simul           lerobot_recorder.py: the repository’s
 ator/utils/                            LeRobotRecorderManager.
                                        domain_randomization.py: reset events (object
                                        positions, lighting). rollout_log.py: writer of the rollout
                                        log.
 packages/simulator/assets/             USD scenes and object assets.
 packages/data_verification/            Verification store: dataset and rollout-log readers, OWL
                                        ontology, SHACL rules, and one verifier per generalization
                                        axis under axes/.
 eval/                                  Evaluation file of each task, used by rollout.py.
 specs/<task>/                          Shipped spec of each task, one per axis.
 queries/                               Example SPARQL queries.
 scripts/datagen/generate.py,           Data collection with the state machine and with keyboard
 scripts/teleop.py                      teleoperation.
 scripts/store.py                       Command-line interface of the verification store (ingest,
                                        verify, compare, explore, query).

                                                  10

## Page 11

 Path                                      Content
 scripts/rollout.py                        Runs a trained LeRobot checkpoint in the simulator and
                                           reports the success rate.
 docs/, tests/                             Markdown guides, and unit tests (make test).
 Dockerfile, Makefile,                     Container image, the make targets, and the pinned versions
 requirements-sim.txt                      of the simulator environment.
 datasets/, outputs/,                      Recorded datasets, training and rollout outputs, checkpoints,
 checkpoints/, stores/                     and verification stores. Not tracked by Git.

5.3 Tasks
    The three predefined tasks are summarized below. Figure 4 shows them.

 Task                 Cup Stacking                 Cutlery Arrangement          Toy Blocks Collection
 Task ID              HCIS-CupStacking-S           HCIS-CutleryArrang           HCIS-ToyBlocksColl
                      ingleArm-v0                  ement-SingleArm-v0           ection-SingleArm-v
                                                                                0
 Objects in           blue_cup, pink_cup           plate, fork, knife           green_block,
 env.scene                                                                      blue_block,
                                                                                red_block,
                                                                                storage_box
 Task text,           “pick up the blue cup        “place the fork on the       “pick up the bridge, the
 referencing          and place it on the pink     left and the knife on the    cylinder and the triangle
 objects based on     cup.”                        right of the plate.”         and place them into the
 name                                                                           storage box.”
 Task text,           “pick up the blue object     “place the pink object       “pick up the green
 referencing          and place it on the pink     on the left and the          object, the blue object
 objects based on     object.”                     orange object on the         and the red object and
 color                                             right of the plate.”         place them into the
                                                                                storage box.”
 Success term         Blue cup within 2 cm of      Fork and knife each          Every block inside the
                      the pink cup in x and in     inside a 10 × 10 cm          storage-box footprint
                      y, and 8–10 cm higher.       square centred 12 cm         (0.296 × 0.209 m) shrunk
                                                   from the plate centre;       by 1 cm per side (box
                                                   fork at smaller x (the       frame), and 0–11 cm
                                                   robot’s left), knife at      above the box bottom.
                                                   larger x.
 Episode length in    20 s                         40 s                         60 s
 rollout

    The randomization at every reset (Section 3.2) shifts the object positions by a few centimetres, changes
the intensity and color temperature of the scene light rect_light, and picks the name or color form of
the task text. Object rotation and color never change.
    The task configurations are in packages/simulator/src/simulator/tasks/<task>/<task
>_env_cfg.py. The shared robot, camera, action, and timing settings are in template/single_arm_
franka_cfg.py.

                                                     11

## Page 12

![Figure 4a: Cup Stacking](../Assets/course-project-spec/fig-04a-cup-stacking.png)

*Figure 4a: Cup Stacking* (1753x1015 px)

![Figure 4b: Cutlery Arrangement](../Assets/course-project-spec/fig-04b-cutlery-arrangement.png)

*Figure 4b: Cutlery Arrangement* (1763x1013 px)

![Figure 4c: Toy Blocks Collection](../Assets/course-project-spec/fig-04c-toy-blocks-collection.png)

*Figure 4c: Toy Blocks Collection* (1791x1017 px)

         (a) Cup Stacking                  (b) Cutlery Arrangement              (c) Toy Blocks Collection

                             Figure 4: Overview of the three predefined tasks.

5.4 Data Collection
   Record demonstrations in the simulator shell with one of two provided methods. Every recording
command needs --enable_cameras because the dataset contains camera images.

                        State machine                                Keyboard teleoperation
 Script                 scripts/datagen/generate.py                  scripts/teleop.py
 Controller             A scripted state machine per task            A person, through the keyboard
 Saved episodes         Those that pass the state machine’s          Those that the operator marks with
                        own success check                            success
 Display                GUI or --headless                            GUI only

5.4.1 State Machine

python scripts/datagen/generate.py \
    --task <task_id> \
    --num_demos 50 \
    --device cuda --enable_cameras --headless \
    --record --use_lerobot_recorder \
    --lerobot_dataset_repo_id <HF_USER>/<repo_name>

 • --task specifies one of the following task IDs: HCIS-CupStacking-SingleArm-v0, HCIS-Cut
   leryArrangement-SingleArm-v0, or HCIS-ToyBlocksCollection-SingleArm-v0.
 • --num_demos is the number of attempts, successful or not. Only successful attempts are saved, so
   the dataset usually has fewer episodes.
 • --record --use_lerobot_recorder --lerobot_dataset_repo_id <HF_USER>/<repo_n
   ame> records into datasets/<HF_USER>/<repo_name>. Without --record, nothing is saved.
 • --resume appends to an existing dataset with the same id. --seed sets the random seed (default:
   current time).
   The state machine reads the object positions after each reset, moves through its phases (for example
hover, approach, grasp, lift, move, lower, release), and aborts the attempt if an object falls below the table.

5.4.2 Keyboard Teleoperation

python scripts/teleop.py \
    --task <task_id> \
    --teleop_device keyboard \
    --device cuda --enable_cameras \
    --record --use_lerobot_recorder \
    --lerobot_dataset_repo_id <HF_USER>/<repo_name> \
    --num_demos 20

                                                     12

## Page 13

    --num_demos stops the session after that many saved episodes (0, the default, runs until Ctrl+C).
--sensitivity scales the motion per key press. The other options are as for the state machine. The
Isaac Sim window needs the keyboard focus. The keys move a target pose of the hand, and an inverse
kinematics solver turns it into joint targets:

   Key                               Action
   B                                 Start control; recording of the episode starts here
   W / S, A / D, K / J               Move the hand forward (+y) / backward (−y), left (−x) / right
                                     (+x), and up (+z) / down (−z), in the Isaac Sim world frame.
   H/L                               Pitch (− / +)
   U/I                               Roll (− / +)
   E/Q                               Yaw (− / +)
   C/M                               Open / close the gripper
   N                                 Save the episode and reset
   R                                 Discard the episode and reset

    The script does not apply the task’s success check. Press N only when the task is solved as defined
in Section 5.3, and R otherwise. After every reset, press B to start control again.

5.4.3 Adjusting the Collection
    Groups may adjust the collection to target the data they need, and report the changes as part of their
data-collection design. For example:
  • the state machine constants at the top of datagen/state_machine/<task>.py.
  • the object randomization ranges, start positions, or success check in the task configuration.
  • the light ranges intensity_range and color_temperature_range of the randomize_light_
    conditions event.
  • how often the task text refers to the objects by color, with reference_weights.
    Rollout always uses the files in eval/, so these changes affect only the recorded data.

5.4.4 Recorder and Dataset
     Students are required to record with --use_lerobot_recorder, which attaches the repository’s
LeRobotRecorderManager and writes a LeRobot v3 dataset. Without it, --record writes an HDF5
file that can be neither trained on nor verified. It extends LeIsaac’s recorder with the columns that data
verification reads, in addition to the rollout contract of Section 5.7:

   Column                            Content
   object_position.<name>            (3,) float32. Position [𝑥, 𝑦, 𝑧] in metres, relative to the
                                     environment origin, of each tracked object. Fixed objects such
                                     as plate and storage_box have no column.
   lighting.rect_light               (2,) float32. Light intensity and color temperature in kelvin.
   object_color.<name>               (3,) float32. Diffuse color [𝑟, 𝑔, 𝑏] of each object that the task
                                     text refers to. It shows that the object itself never changes.
   task_index                        int64. Index of the episode’s task instruction in the dataset’s
                                     meta/tasks.parquet file.

    Language-conditioned policies (for example GR00T, 𝜋0 , or SmolVLA) use the task text as instruc-
tion, whereas Diffusion Policy and ACT ignore it.
    Further behavior of the recorder:

                                                   13

## Page 14

 • One frame is written per env.step() at 60 fps. The first 5 steps after each reset are skipped.
 • An episode is saved at the next reset if it succeeded, and dropped otherwise.
 • The dataset goes to datasets/<HF_USER>/<repo_name>. If the folder exists, recording stops with
   FileExistsError; use --resume to append.
 • Stop with Ctrl+C. A process killed with kill -9 leaves a dataset that cannot be loaded.

5.4.5 Check Your Dataset
1. Inspect the collected dataset using the LeRobot dataset visualizer [32], which loads datasets by
   their Hugging Face repository ID. Verify that the first frame shows the reset scene, the last frame
   shows task completion, both cameras display the correct views, and the state curves reflect the robot’s
   movements.
2. Load it and look at the numbers:
           from lerobot.datasets.lerobot_dataset import LeRobotDataset

           ds = LeRobotDataset("<HF_USER>/<repo_name>", root="datasets/<HF_USER>/<
           repo_name>")
           print(ds.num_episodes, ds.num_frames, ds.fps)
           print(list(ds.features))

3. Verify the dataset against your specs (Section 5.5). It is a coverage diagnostic and does not replace
   visual inspection.

5.5 Data Verification
    All verification goes through one verification store per dataset (stores/<repo_name>/), which
holds the dataset, your specs, every result (including rollout comparisons) as Turtle files, and coverage
figures. The commands run in the general environment from the repository root. Each axis has a guide
in docs/: object_pose.md, image_augmentation.md, and object_property.md.

5.5.1 Ingest the Dataset

uv run python scripts/store.py ingest --dataset datasets/<HF_USER>/<repo_name>

    This creates stores/<repo_name>/dataset.ttl: each episode with its frame count, task text,
and the value of every factor at its first recorded frame. Only the metadata and Parquet files are read,
so it takes seconds. Run it again after recording more episodes; it removes the previous results, which
described the old episodes.

5.5.2 Write the Specs
    A spec is a small Turtle file that states your requirement for one axis. The repository ships one
per axis and task in specs/<task>/, with every value set to "TODO" except the reference phrases in
object_property.ttl, which are filled from the evaluation file:

    File                                Axis (STAR-Gen)              Factor checked
    object_pose.ttl                     Object Poses (VB-POSE)       object position
    image_augmentation.ttl              Image Augmentations          lighting
                                        (V-AUG)

                                                   14

## Page 15

    object_property.ttl                 Object Properties            referencing objects by color
                                        (S-PROP)

    Copy the files of the axes you are going to check, for example into my_specs/, and replace every
"TODO". Keep the filled-in name and color phrases; they are the evaluation’s wording. If a group changes
them, instructions that use other wording count as unrecognized references. Numbers are written without
quotes; text keeps its quotes. Each file is commented, and the axis guide explains how to choose each
value. An axis without a spec file is not checked. The file name is the spec’s name in reports.

5.5.3 Verify and Read the Report

uv run python scripts/store.py verify --store stores/<repo_name> \
    --spec my_specs/object_pose.ttl

    verify checks each spec file, checks the dataset against it, prints one report per spec, and writes
the results to stores/<repo_name>/findings/. Append the specs of other axes after the first one
(the same as repeating --spec). Each report starts with the store, the spec, and the number of episodes,
followed by one block per requirement (see the axis guides). The lines are:
 • ERROR: the check could not run, for example a TODO is left or a column is missing.
 • VIOLATION: a requirement is not met, for example a cell has too few episodes.
 • WARNING: allowed but worth knowing, for example an episode outside the required area. It does
   not count toward coverage.
 • RESULT: coverage spec met when the spec has no error and no violation.
    The exit code is 0 when every spec is met and 1 otherwise. Useful options: --strict also fails on
warnings, --no-figures skips coverage figures, --format auto|table|text chooses the output
(auto prints tables on a terminal and plain text when redirected), and --json <file> writes the full
result. The report shows at most 10 lines per kind (VIOLATION, WARNING, ERROR); all findings are
stored in findings/. The store keeps exactly the specs of the last verify, and verify deletes the
earlier compare results of the specs it checks, so run compare again afterwards. Each verify replaces
the figures in stores/<repo_name>/figures/; for example, verifying only Object Poses removes a
lighting figure from an earlier verification. explore summarizes the store:
uv run python scripts/store.py explore --store stores/<repo_name>

5.5.4 Query the Store
    Every fact and result in the store can be queried with SPARQL, locally and without a server. Examples
are in queries/, for instance uncovered_cells.rq, which lists the cells that need more episodes:
uv run python scripts/store.py query --store stores/<repo_name> \
    --query-file queries/uncovered_cells.rq
uv run python scripts/store.py query --store stores/<repo_name> \
    --query-text 'SELECT (COUNT(?e) AS ?n) WHERE { ?e a cp:Episode }'

    SELECT prints a table, and the prefix cp: is predefined. Compare numbers with FILTER, because
indices are stored as xsd:nonNegativeInteger.

5.6 Training
   Training runs in the general environment (Section 5.1).

                                                   15

## Page 16

lerobot-train \
  --dataset.repo_id=<HF_USER>/<repo_name> \
  --policy.type=<type> \
  --policy.device=cuda \
  --policy.repo_id=<HF_USER>/<policy_name> \
  --output_dir=outputs/train/<job_name> \
  --job_name=<job_name> \
  --wandb.enable=true

 • --dataset.repo_id downloads the dataset from the Hugging Face Hub. To train on a local copy,
   also pass --dataset.root=datasets/<HF_USER>/<repo_name>.
 • --policy.type: the policy [3]. We encourage diffusion, act, and groot; smolvla, xvla,
   pi0, and pi05 are also available. Each policy has its own --policy.* options, such as --pol
   icy.chunk_size for ACT. The command for each policy and the GPU memory it needs are in
   docs/lerobot_training.md.
 • --policy.device: the device to train on.
 • --policy.repo_id: the Hugging Face repository to which the trained policy is pushed (needs
   hf auth login); --policy.push_to_hub=false skips the push.
 • --output_dir, --job_name: the folder for the results, which must not exist yet, and the name of
   the run.
 • --wandb.enable: logs the training curves to Weights & Biases (needs wandb login).
 • --policy.n_action_steps: the number of actions that rollout executes open loop after each
   inference. rollout.py uses the value stored in the checkpoint unless you pass --policy_action
   _horizon.
 • Reduce --batch_size if you run out of GPU memory.
    Training takes from a few hours to more than a day, depending on the dataset size and the GPU.
Checkpoints are written to <output_dir>/checkpoints/<step>/pretrained_model, and checkp
oints/last points to the latest one. Each checkpoint contains config.json, model.safetensors,
and the pre- and post-processor files with the normalization statistics. See the LeRobot documentation
[3] for all options.

5.7 Rollout
   Run the evaluation in the simulator shell:
python scripts/rollout.py \
  --task=eval/cup_stacking_eval.py \
  --policy_type=lerobot-diffusion \
  --policy_checkpoint_path=outputs/train/<job_name>/checkpoints/last/pretrained_model
    \
  --device=cuda --enable_cameras \
  --eval_rounds=50

 Flag                                Meaning
 --task                              The evaluation file: eval/cup_stacking_eval.py,
                                     eval/cutlery_arrangement_eval.py, or
                                     eval/toy_blocks_collection_eval.py.

                                                 16

## Page 17

 Flag                                    Meaning
 --policy_type             Required. lerobot-<type>, where <type> is the
                           --policy.type used in training: lerobot-diffusion, -act,
                           -groot, -smolvla, -xvla, -pi0, or -pi05. -vqbet, -tdmpc,
                           and -sac are not supported. -pi0 and -pi05 need an extra
                           setup described in docs/rollout.md.
 --policy_checkpoint_path  Required. The pretrained_model folder of the checkpoint.
 --device=cuda             Runs simulation and inference on the GPU.
 --enable_cameras          Required, because the policy needs camera images.
 --eval_rounds             Total number of evaluation episodes over all environments. The
                           default 0 never stops by itself (each episode runs until success or
                           a reset with R) and prints no success rate; use a positive value
                           for a graded run.
 --num_envs                Number of environments simulated in parallel (default 1).
 --policy_action_horizon   Optional. Actions executed per inference; overrides
                           n_action_steps of the checkpoint. Must be positive and at
                           most the actions one inference predicts.
 --policy_language_instruc Optional. Task text for language-conditioned policies, the same
 tion                      in every episode. By default each episode gets its own task text.
 --episode_length_s        Timeout of each episode in seconds. Default: the task’s graded
                           length (20, 40, or 60 s).
 --seed                    Seed of the object position and lighting randomization (default
                           42). Keep it fixed to compare checkpoints.
 --headless                Run without the GUI, which is faster.

     An episode ends as soon as the success term of the evaluation file becomes true, or at the timeout.
The script prints the episode length and action horizon in use at start, the success rate after every round,
and the final success rate at the end.
     Every rollout also writes a log, outputs/rollout/<timestamp>.jsonl, without any flag. It has
a header line (evaluation file, seed, checkpoint) and one line per episode with its status, the factor values
it started with, and the task text given to the policy.

Rollout Contract. You may customize the input and output features in your experiments. Just remem-
ber to keep your policy consistent with the rollout contract. The default input features are:

 Key                             Direction dtype             shape            meaning
 observation.state               Input        float32        (9,)            Measured joint positions, in
                                                                             the order panda_joint1..7,
                                                                             panda_finger_joint1, pa
                                                                             nda_finger_joint2. Arm in
                                                                             rad, fingers in m.
 observation.images.f            Input        image/video (480, 640,         RGB uint8, height × width ×
 ront                                                     3)                 channels (HWC), from the
                                                                             fixed front camera.
 observation.images.w            Input        image/video (480, 640,         RGB uint8, HWC, from the
 rist                                                     3)                 wrist camera.

                                                    17

## Page 18

 task                            Input        string         —                The task text of the episode.
                                                                              Language-conditioned policies
                                                                              (GR00T, SmolVLA, 𝜋0 , ...)
                                                                              use it; Diffusion Policy and
                                                                              ACT ignore it.
 action                          Output       float32        (8,)             [0:7] absolute joint position
                                                                              targets in rad; [7] gripper:
                                                                              < 0 closes, ≥ 0 opens. Use ±1.

5.8 Compare Your Dataset with a Rollout
   The dataset check compares the dataset with your own requirement. After the rollout has ended,
compare the rollout log with the dataset store used to train the policy, against the same specifications:
uv run python scripts/store.py compare --store stores/<repo_name> \
    --spec my_specs/object_pose.ttl \
    --rollout-log outputs/rollout/<timestamp>.jsonl

     The log is read at each compare and is never added to the store; only the result of the comparison is
written to stores/<repo_name>/findings/. For every spec, compare prints a report (tables on a
terminal, plain text when redirected, see --format) and writes coverage figures to stores/<repo_n
ame>/figures/compare/. The figures include dataset episodes per cell and rollout runs colored by
success rate. Append the specs of other axes after the first one (the same as repeating --spec). For each
completed run, each axis independently determines whether the dataset covers it. A run is considered in-
distribution only if it is covered across all axes specified in the spec. The report compares the success rate
inside and outside the distribution, and suggests what to record next (--no-hints hides the suggestions).
A much lower success rate outside points to missing data rather than the model. With two or more spec
files, a final COMBINED block counts a run as in distribution only when every spec file does. Repeating
record, verify, train, rollout, and compare closes the gaps round by round.

6 Grading
6.1 Assessment Rubric
    The submitted work is assessed based on data quality, policy performance, evaluation methodology,
reproducibility, and the quality of the report and presentation. Automated evaluation scripts may be used
to verify task success rates, dataset coverage, reproducibility, and required files.
 • Entry Level:
   The Entry Level assesses the group’s ability to complete the provided robot learning pipeline, includ-
   ing demonstration data collection, policy training and evaluation, dataset verification, and iterative
   improvement. Assessment considers the quality and validity of the collected demonstrations, the
   rigor and reproducibility of policy training and evaluation, the quality of dataset coverage and gen-
   eralization analysis, and the group’s ability to identify evaluation failures and make evidence-based
   improvements. Groups are expected to support their analysis with experimental results and before-
   and-after comparisons.
 • Advanced Level:
   The Advanced Level assesses the group’s ability to independently design and implement a customized
   manipulation task and adapt the provided robot learning pipeline accordingly. Assessment consid-
   ers the originality and technical quality of the task and environment design, the adaptation of the
   learning pipeline and ontology-based verification tools, and the completeness and reproducibility of
   the implementation. Groups are also expected to justify their design choices, analyze experimental

                                                       18

## Page 19

   results and failure cases, discuss limitations, and identify potential improvements and challenges for
   real-world deployment.
 • Technical Report: The report is assessed based on completeness, technical accuracy, clarity, con-
   ciseness, and the quality of experimental analysis and evidence. It must provide a concise yet compre-
   hensive account of the task, data collection pipeline, policy training procedure, evaluation protocol,
   dataset verification, experimental results, iterative improvements, limitations, and lessons learned.
   Required report contents are specified in Section 6.4.
 • Presentation: Whether a presentation is required and whether it should be delivered as a recorded
   video or an in-person presentation are determined by each institution. Students should refer to their
   institution’s announcements for specific requirements. The presentation is assessed based on clarity,
   technical depth, and the quality of explanations and insights. Specific presentation requirements are
   provided in Section 6.3.
 • Leaderboard Bonus: If applicable, a leaderboard will rank groups by their success rates on pri-
   vate test configurations designed to evaluate generalization to unseen scenarios. The top-performing
   group in each of the three predefined tasks may receive additional bonus credit, subject to the grading
   policy of the partner institution.

6.2 Grade Allocation
    Grade allocation may vary depending on whether the Advanced Level is offered. When applicable,
leaderboard performance may also contribute additional bonus points to the final grade. Specific grading
policies are determined by each partner institution.

6.3 Presentation Format
    There is no strict format required for the presentation. Students are encouraged to organize their
presentations in a clear manner that communicates their work. All presentations must be delivered in
English. If a presentation video is required by the partner institution, groups completing the Advanced
Level must include both the Entry Level and Advanced Level work in the same video. The presentation
must not exceed 15 minutes, including Advanced Level work if completed, and should cover the following
key aspects:
1. Task Description: A clear description of the assigned task, problem setting, and project objectives.
2. Pipeline and Method Modifications: An explanation of any modifications or improvements made
   to the provided pipeline, models, verification tools, or codebase.
3. Key Learnings and Insights: A reflection on the knowledge and experience gained throughout the
   project, including challenges encountered, solutions explored, and key takeaways.
    A well-structured presentation should emphasize clarity, technical depth, and critical reflection, rather
than simply reporting results.

6.4 Report Format
    The report must be submitted as a single English PDF. Groups completing both levels must clearly
distinguish the Entry Level and Advanced Level sections using separate headings or annotations. In addi-
tion, the report must not exceed 15 pages, including references and appendices. Students are encouraged
to present their work concisely, focusing on essential technical details, experimental evidence, and key
findings. Supplementary materials may be included in the appendices.
 • Entry Level Work: Complete all report items except those marked ”(Advanced)”.
 • Advanced Level Work: Only groups that complete the Advanced Level should include and complete
   the items marked ”(Advanced)”.
    All groups must follow the required report structure in order:

                                                     19

## Page 20

1. Task Description
    • Introduce the task you are working on.
    • (Advanced) Describe the motivation behind the proposed new task.
2. Data Collection
    • Report the total number of collected episodes and the proportion contributed by each data collec-
      tion method:
       – State machine.
       – Keyboard teleoperation.
       – Self-implemented method.
    • (Optional) If you implemented your own data collection methods, provide your justifications and
      implementation details.
    • Provide visualizations of the collected data using the provided tool.
    • (Advanced) Describe your changes and design improvements compared to the Entry Level im-
      plementation.
3. Policy Training
    • Model Architecture.
       – Describe the model architecture and its key configurations.
       – (Optional) If you modified the original architecture, explain the changes, motivations, and
         observations.
    • Training Procedure.
       – Describe the overall training procedure.
       – List and explain the key training hyperparameters and optimization settings.
       – (Optional) If you adopted a different training procedure, describe your approach and explain
         the reasons behind your design choices.
4. Experimental Results
    • Data Quality Analysis.
       – List the selected generalization axes, describe the corresponding requirements defined in the
         spec, and explain the rationale behind the chosen values.
       – Present the dataset verification results and identify which requirements are satisfied and which
         are not.
       – Include the coverage figures as supporting evidence.
       – Compare rollout success rates within and beyond the dataset’s coverage.
       – Assess whether the collected data is suﬀicient for the task and describe the changes made in
         the subsequent data collection iteration.
    • Quantitative and Qualitative Results of Policy Models.
       – Provide figures of training loss curves to illustrate the learning process of your models. De-
         scribe and analyze your results, including performance trends and convergence behavior.
       – Report the policy’s success rate across 𝑁 rollout trials, specifying the number of trials and
         the criteria for a successful rollout.
       – Provide screenshots of the rollout procedure using your trained policy.
       – Include any additional results you would like to share.
    • (Advanced) Performance Evaluation.
      Students are expected to provide a detailed description and analysis of the performance evaluation
      conducted on their customized tasks.
       – Clearly describe the evaluation criteria and environment configurations.

                                                  20

## Page 21

         – Explain the rationale behind the chosen evaluation criteria and environment configurations.
         – Present and analyze the evaluation results using tables, figures, or numerical metrics, where
           applicable.
         – Evaluate the effectiveness of the provided verification tools on customized tasks, and ana-
           lyze how iterative verification and data refinement affect data quality and model performance
           across iterations.
5. Discussion
   Share your insights, challenges encountered during the project, and lessons learned. You may also
   discuss potential improvements or future directions.
6. Work Distribution
     • Describe each team member’s assigned tasks and responsibilities.
     • Specify each team member’s percentage of work contribution. The total contribution percentages
       across all team members must sum to 100%.
7. Resources Provide publicly accessible links to the following resources:
     • the Hugging Face datasets used;
     • the Hugging Face checkpoint with the best final performance;
     • the GitHub repository.

7 Submission
    The submission package consists of a single PDF report and, if required by the institution, a presen-
tation video. Deadlines, late-submission penalties, and submission platforms are determined by each
institution. Students must follow their institution’s announcements and instructions.

7.1 Submission Package
    Please submit <group-id>_cp.zip to the designated submission platform. Please use the following
structure at the zip root and avoid adding an extra enclosing directory:
<group-id>_cp.zip
|-- report.pdf
`-- video.mp4 (if required)

7.2 Submission Rules
 • Submission Requirements: All submissions must follow the specified packaging and formatting
   requirements. Non-compliance may result in penalties according to the institution’s policy.
 • Deadline and Late Submission: Students must follow the submission deadline and late-submission
   policy announced by their institution.
 • Plagiarism: All submitted work must be original. Unauthorized copying of code or report content
   from other students or public sources is prohibited and will be handled according to the institution’s
   academic integrity policy.
 • Repository Content: Do not commit sensitive information, such as access tokens, or large runtime
   artifacts, such as datasets and checkpoints, to the GitHub repository. Share datasets and checkpoints
   through the Hugging Face Hub instead.

                                                   21

## Page 22

References
 [1] NVIDIA Corporation, Nvidia isaac sim: Robotics simulation and synthetic data generation, htt
     ps://developer.nvidia.com/isaac/sim, Accessed: 2026-10-05, 2026.
 [2] Isaac Lab Contributors, Isaac Lab Documentation, https://isaac-sim.github.io/Isaac
     Lab/main/index.html, Accessed: 2026-10-25.
 [3] R. Cadene et al., Lerobot: State-of-the-art machine learning for real-world robotics in pytorch,
     https://github.com/huggingface/lerobot, 2024.
 [4] X-Humanoid, ArtVIP: Articulated Objects, Hugging Face Datasets, Accessed: 2026-10-26. [On-
     line]. Available: https://huggingface.co/datasets/X-Humanoid/ArtVIP/tree/main
     /Articulated_objects
 [5] Synthesis, Synthesis, Online platform, Accessed: 2026-10-26. [Online]. Available: https://syn
     thesis.extwin.com/%5C#/home
 [6] USD Assets Working Group, USD Assets, GitHub repository, Accessed: 2026-10-26. [Online].
     Available: https://github.com/usd-wg/assets/tree/main
 [7] NVIDIA Corporation, NVIDIA Omniverse, https://www.nvidia.com/en-us/omniverse/,
     Oﬀicial NVIDIA Website, 2026.
 [8] M. Mittal et al., “Isaac lab: A gpu-accelerated simulation framework for multi-modal robot learn-
     ing,” arXiv preprint arXiv:2511.04831, 2025.
 [9] LightwheelAI, LeIsaac: Teleoperation and Data Collection with LeRobot in Isaac Lab, https:
     //github.com/LightwheelAI/leisaac, Accessed: 2026-10-27.
[10]   Hugging Face, LeRobotDataset v3.0, https://huggingface.co/docs/lerobot/lerobot-d
       ataset-v3, Accessed: 2026-10-27.
[11]   C. Chi et al., “Diffusion policy: Visuomotor policy learning via action diffusion,” in Proceedings
       of Robotics: Science and Systems (RSS), 2023. DOI: 10.15607/RSS.2023.XIX.026 [Online].
       Available: https://arxiv.org/abs/2303.04137
[12]   T. Z. Zhao, V. Kumar, S. Levine, and C. Finn, “Learning fine-grained bimanual manipulation with
       low-cost hardware,” in Robotics: Science and Systems (RSS), 2023. [Online]. Available: https:
       //arxiv.org/abs/2304.13705
[13]   NVIDIA et al., “GR00T N1: An open foundation model for generalist humanoid robots,” in arXiv
       preprint, Mar. 2025. arXiv: 2503.14734.
[14]   Wikipedia contributors, Imitation learning — Wikipedia, the free encyclopedia, https://en.wi
       kipedia.org/wiki/Imitation_learning, Accessed: 2026-10-05, 2026.
[15]   Wikipedia contributors, Teleoperation, https://en.wikipedia.org/wiki/Teleoperation,
       Wikipedia, accessed October 5, 2026, 2026.
[16]   MDN Web Docs contributors, State machine, https://developer.mozilla.org/en-US/do
       cs/Glossary/State_machine, MDN Web Docs, accessed October 5, 2026, 2026.
[17]   Wikipedia contributors, Motion planning, https://en.wikipedia.org/wiki/Motion_plan
       ning, Wikipedia, accessed October 5, 2026, 2026.
[18]   Hugging Face, LeRobot: Open-source ai for real-world robots, https://huggingface.co/le
       robot, Accessed: 2026-11-16.
[19]   S. Belkhale, Y. Cui, and D. Sadigh, “Data quality in imitation learning,” in Advances in Neural
       Information Processing Systems, vol. 36, 2023. [Online]. Available: https://arxiv.org/abs
       /2306.02437

                                                   22

## Page 23

[20]   S. Kulkarni, R. Dhar, and Y. Cui, “Learning from the best: Smoothness-driven metrics for data
       quality in imitation learning,” in Proceedings of the 42nd International Conference on Machine
       Learning, 2025. [Online]. Available: https://arxiv.org/abs/2604.23000
[21]   N. Sojib, S. Arthanat, and M. Begum, “An eﬀicient metric for data quality measurement in imita-
       tion learning,” arXiv preprint arXiv:2605.01544, 2026. [Online]. Available: https://arxiv.o
       rg/abs/2605.01544
[22]   J. Hejna et al., “Robot data curation with mutual information estimators,” in Proceedings of Robotics:
       Science and Systems, 2025. [Online]. Available: https://arxiv.org/abs/2502.08623
[23]   S. Dass, A. Khaddaj, L. Engstrom, A. Madry, A. Ilyas, and R. Martín-Martín, “Datamil: Select-
       ing data for robot imitation learning with datamodels,” in International Conference on Learning
       Representations, 2026. [Online]. Available: https://arxiv.org/abs/2505.09603
[24]   H. Wang, W. Ou, Y. Zhou, Y. Liu, and Y. Xiao, Towards generalizable robotic data flywheel:
       High-dimensional factorization and composition, 2026. arXiv: 2603.25583 [cs.RO]. [Online].
       Available: https://arxiv.org/abs/2603.25583
[25]   J. Gao, S. Belkhale, S. Dasari, A. Balakrishna, D. Shah, and D. Sadigh, “A taxonomy for evaluating
       generalist robot manipulation policies,” IEEE Robotics and Automation Letters, 2026. [Online].
       Available: https://arxiv.org/abs/2503.01238
[26]   N. Guarino, D. Oberle, and S. Staab, “What is an ontology?” In Handbook on Ontologies, S. Staab
       and R. Studer, Eds., Springer, 2009, pp. 1–17.
[27]   W3C OWL Working Group, “OWL 2 Web Ontology Language: Document Overview,” World
       Wide Web Consortium (W3C), W3C Recommendation, Dec. 2012. [Online]. Available: https:
       //www.w3.org/TR/owl-overview/
[28]   W3C, RDF 1.1 Turtle: Terse RDF Triple Language, https://www.w3.org/TR/turtle/, W3C
       Recommendation, 2014.
[29]   W3C, Shapes Constraint Language (SHACL), https://www.w3.org/TR/shacl/, W3C Rec-
       ommendation, 2017.
[30]   Hugging Face, Hugging face, Online platform for machine learning models, datasets, and applica-
       tions, 2024. [Online]. Available: https://huggingface.co/
[31]   L. Biewald, Experiment tracking with weights and biases, Software available from wandb.com,
       2020. [Online]. Available: https://www.wandb.com/
[32]   Hugging Face, LeRobot Dataset Visualizer, https://huggingface.co/spaces/lerobot/vi
       sualize_dataset, 2026.

                                                    23
