# Glows AI Walkthrough

Source: `team_docs/GlowsAI Walkthrough.pdf` (18 slides). The slides are screenshots, so this version is OCR of each rendered page (`pdftoppm` 150 dpi + `tesseract`). Text may contain recognition slips; the page image next to each section is authoritative.

## Slide 1: Glows AI Walkthrough - cover and contents

![Slide 1](../Assets/glowsai-walkthrough/page-01.png)

Quick Start: Glows Al Walk Through Contents 1. Login to Glows Al, create an instance, and SSH access

2. VNC (Virtual Network Computing) setup N ;

{~ 3. Conda Environment Conflicts HCIS Lab

## Slide 2: Glows AI - platform overview

![Slide 2](../Assets/glowsai-walkthrough/page-02.png)

Glows Al O is an integrated platform that delivers everything needed to develop Al models and APPs, all within one suite.

tf) Glows.ai (_ Seale Fast, Scale Smart ) Next-Gen Globally Distributed Al Cloud Build, train, deploy, and scale with unparalieled ease

Human-centered Intelligent Systems Lab

## Slide 3: Get started

![Slide 3](../Assets/glowsai-walkthrough/page-03.png)

Get started e We utilize the computing resources provided by Glows Al. Change Password e Entrypoint Enter your old password

e Upon first login, you are required to change your password.

e Once the password has_ been changed, please notify the relevant team members.

Human-centered Intelligent Systems Lab

## Slide 4: Team vs personal account

![Slide 4](../Assets/glowsai-walkthrough/page-04.png)

Please check whether the URL contains “/team’”. If it does, you are logging in with a team account. If it does not, you are logging in with a

personal account.

G Glows.ai x + Qe & = G Glows.ai x + ae @& & Oe Cc Q & platform.glows.ai/team/login 90% OVPN@® A= ce Cc © = platform.glows.ai/login 90% $F even @ H =

SE oss iy Glows.ci “wii — Personal Account Team Account Welcome To Glows.ai mt | G Continue with Google

Welcome To Glows.ai "* €) Continue with Github Account piece Email Password forgot password?

By registering on our platform means that you have read and agree to Don't have an account yet? Sign up

our EULA, Terms of Service, and Privacy Policy.

Human-centered Intelligent Systems Lab

## Slide 5: Create instance

![Slide 5](../Assets/glowsai-walkthrough/page-05.png)

Create inst iy Glows.ai dh @ create New © My Instances @& Model Route ®& Auto Deploy i= Datadrive

Images ee Snapshots == Mesh Clustering @ Storage Space <> Network Endpoint ©) Private Region

© Platform Billing © Platform Setting 0.490 Credit/h Human-centered Intelligent ance € Snapshots Billing Update 260.000 Credits ©

Pay-as-you-go Subscription Accelerator Type Workload Type Region Poe GPU cPU vGPUs All v Global

GPU Model GPUs GPU RAM Region So NVIDIA GeForce RTX 4090 a 24GB Tw-03 Official My Images Snapshot © | search

4.

5. choose this VM img-d2q8w7q9 img-nib95maqg Windows Server 2025 CUDA 13.2 Windows Server 2025, NVIDIA Driver

596, CUDA 13.2 img-17I3gyqd Windows Server 2022 Windows Server 2022, NVIDIA Driver 561 1 of 10 items

Instance Ordered 1 Systems Lab Isaac Sim 5.1.0 Isaac Lab 2.3.2 For VM, Ubuntu 24.04, NVIDIA Driver

580, Isaac Sim 5.1.0, Isaac Lab 2.3.2,...

img-171354pd Isaac Sim 5.1.0 Ubuntu For VM, Ubuntu 24.04 Server, IsaacSim 5.1.0, NVIDIA Driver 580, Docker,

Avail Unit vCPUs 8 10 img-Syp650q8 Ubuntu 24.04 Docker NV580 For VM, Ubuntu 24.04 Server, NVIDIA

Driver 580, Docker, NVIDIA Container...

img-o7qnwjqz RAGFlow WebUI Autogen Studio For VM, RAGFlow WebU! Autogen Studio of B eo user_dO73bb8d ~

0.490 Credit img-nib95mag - Isaac Sim 5.1.0 Isaac ...

img-Syp6y4I8 Rocky Linux 9.5 For VM, Rocky Linux 9.5 img-Syp68q81 Ubuntu 24.04 Server For VM, Ubuntu 24.04 Server

Show Detail

## Slide 6: Release the GPU instance

![Slide 6](../Assets/glowsai-walkthrough/page-06.png)

Once finish the usage, REMEMBER TO RELEASE THE GPU INSTANCE!!!

Instance Status Running Snapshotting Released ID Name ins-qgiq36Sy NVIDIA GeForce RTX 4090

Config Datadrive Hardware Image IsaacSim 5.1.0 VNC Ports SSH/22, VNC/5901 Kegion Global Region

TW-03 Status Pending Billing Method Cost Action Pay-as-you-go 0.000 Credit = ’ image Description

L40s / RTX 4090 (200GB Disk) Only.For VM, Ubuntu 24.04 Server, IsaacSim 5.1.0, NVIDIA Driver 580,

Docker, NVIDIA Container Toolkit Human-centered Intelligent Systems Lab

## Slide 7: SSH access

![Slide 7](../Assets/glowsai-walkthrough/page-07.png)

SSH access © Create New @ My Instances © Model Route & Auto Deploy @ Storage Space Network Endpoint

© Platform Billing © Platform Setting My Instances Instance Status Region Running Snapshotting Released Global

1D Name Region Status Billing Method ins-4rmopwly NVIDIA GeForce RTX 4090 Tw-03 Pay-as-you-go

Access Monitor Billing Config dri dy rk Group SSH Port 22 VNC Port 5901 SSH Command Service Port

ssh -p 25883 glows@tw-06.access.glows.ai () 25883 User Password glows oO eereeeee ie) ® New Port Forwarding

Cost Action 0.010 Credit Release = ’ SSH Key nactive 2 1 Human-centered Intelligent Systems Lab

## Slide 8: SSH access (continued)

![Slide 8](../Assets/glowsai-walkthrough/page-08.png)

.access.qglows.

06.access.g HA256:YLb1ie31LW+FCX4ZxQ 7rcumz names/address e following ott [hashed name] [hashed

[hashed [hashed [hashed [hashed [hashed [hashed Landscape sbuntu.com/pr« Persist Pwr :Us Human-centered Intelligent Systems Lab

## Slide 9: VNC setup

![Slide 9](../Assets/glowsai-walkthrough/page-09.png)

VNC (Virtual Network Computing) setup VNC allows you to remotely access and control a VM's_ graphical

desktop. This VM _ automatically starts a VNC service on port 5901;

first, log in via SSH and_ run /opt/TurboVNC/bin/vncpasswd Once configured, you can connect to the

VM using a VNC Viewer or other VNC client.

ssh -p 25883 glows@tw-06.access.glows.ai glows@tw-06.access.glows.ai's password:

Welcome to Ubuntu 24.04.1 LTS (GNU/Linux 6.8.0-49-generic x86 6 * Documentation:

* Management:

* Support:

https://help.ubuntu.com https: //lLandscape.canonical.com https: //ubuntu.com/pro System information as of Fri Nov 27 08:17:55 AM UTC 2026

System load: 0.08 Proc es: 2 Usage of /: 32.1% of 98.25GB Users logged in: 6 Memory usage: 1% IPv4 address for enpOs3: 192.168.122.203

Swap usage: 0x 2026 from 192 5 :~$ /opt/TurboVNC/bin/vncpasswd ssword file /home/glows/.vnc/passwd

Would you like to enter a view-only password (y/n)? n >dc } Human-centered Intelligent Systems Lab

## Slide 10: VNC - Windows users

![Slide 10](../Assets/glowsai-walkthrough/page-10.png)

VNC - Windows Users e Download TightVNC: hitos:/www.tightvne.com/download.php Download TightVNC

~ Free, Lightweight, Fast and Reliable Remote Desktop Software Featured: Download TightVNC for Windows (Version 2.8.88)

+ Get MightyViewer (Multi VNC Manager) TightVNC 2.8.88 runs on Windows XP and all later versions (see more details here).

TightVNC: Installer for Windows (64-bit) (2,543,616 bytes) +H eae . for Windows (32-bit) (2,113,536 bytes)

>» Download e download the GPL-licensed C++ source code (3,017,132 bytes) + Change Log " sf . ‘i

+ Report Bugs See What's New in TightVNC 2.8.88 and all previous versions.

* EA:

Licensing / SDK: 5 Rae Need to Monitor and Manage Multiple VNC Remote Desktops?

+ NET Viewer SDK Try MightyViewer, a Multi VNC Viewer for Windows. Monitor multiple remote desktops on one screen and take control of any of them when needed.

Use it as an advanced TightVNC Viewer with an address book, tabbed connections and multi-monitor support.

* Server for Unix/Linux + Server for macOS Information: Download the 30-Day Trial + Documentation 2 — |

+ Mailing Lists Fully functional. No registration required.

Privacy Policy Historical Products:

TightVNC v1.3 (old) TightVNC Java Viewer REB Player (Java) TightVNC Licensing Terms There are two licensing options available for Tight VNC 2.x software:

Tight Decoder (src) 1. GNU GPL (GNU General Public License version 2) - completely free but does not allow mixing with closed-source products.

MAIC Reflector “Ualx’ 2. Commercial source code license. Unlike GPL, it allows integrating the software into proprietary products, gh it's not free. Read more about commercial licensing.

i peat Us Older Versions of TightVNC If you need a version working in Windows 95/98/ME, Windows NT 4.0, or in Unix-like systems (i

Human-centered Intelligent Systems Lab Linux), download TightVNC 1.3.10.

## Slide 11: VNC - Windows users (installation options)

![Slide 11](../Assets/glowsai-walkthrough/page-11.png)

VNC - Windows Users During the installation process, please select “Typical” installation.

Additionally, please ensure that both the upper and lower options are set to “Do not change.”

tf TightVNC Setup - Choose Setup Type ~ Choose the setup type that best suits your needs &S

Installs the most common program features. Recommended for most users.

Custom Allows users to choose which program features will be installed and where they will be installed. Recommended for advanced users.

All program features will be installed. Requires the most disk space.

Human-centered Intelligent Systems Lab TightVNC Server: Set Passwords Please protect your TightVNC Service. Make sure to enter a password for remote access.

Also, it might be a good idea to use administrative password on multi-user systems.

Password for Remote Access @Do not change O)Do not use password protection (DANGEROUS!) O)Require password-based authentication (make sure this box is always checked!)

Enter password:

Confirm password:

Administrative Password @Do not change O)Do not use password protection © Protect control interface with an administrative password

Enter password:

Confirm password:

[ox]

## Slide 12: VNC - Windows users (connect)

![Slide 12](../Assets/glowsai-walkthrough/page-12.png)

==} TightVNC Viewer VNC - Windows Users ome e Finally, open TightVNC Viewer, enter the Remote Host, click Connect, enter

the password you previously set [link].

@ My instances © Mocs nents Instance Status Region VNC log in info & Auto Deploy £ pshotting " d Global

™ Datadrive 1D Name Region Status Billing Method Cost Action © images & Snapshots ins-4rmopwly NVIDIA GeForce RTX 4090 Tw-03 Running Pay-as-you-go 0.190 Credit Release = ’

oS Mesh Clustering Access Monitor Billing Config Group New TightVNC Connection = x jaa = Remote Host: [tw-06.access.glows.ai:26177] v] [connect]

©) Network Endpoint VNC Comman 4 Service Port Enter a name or an IP address, To specify a port number, =

append it after two colons (for example, mypc::5902). Options.

vnc://tw-06.access.glows.ai:26177 ( 26177 & e Reverse Connections ‘ ‘ — ow" Listening mode allows people to attach to :

El] Private Region glows @ * tes chien, peas instr atrerag areca ti) TightVNC Viewer @ New Port Forwarding Use the password TightVNC is cross-platform remote control software.

Platform Billi = Its code is available to everyone, either freel o illing you previously set. iG (GNU GPL lcense) or commerdaly (with no GPL restrictions).

© Platform Setting Version info... Licensing Configure...

1 Human-centered Intelligent Systems Lab

## Slide 13: VNC - macOS users

![Slide 13](../Assets/glowsai-walkthrough/page-13.png)

Vnc Authentication Connected to: | tw-06.access.glows.ai:26177 Password: e| t QAaBal ws —& Terminal - glows@4rmo. Lay

File System esktop (on 4rmopwly) a Terminal Ta Inv(env_isaaclab) glows@4rmopwly pone Fri Nov 27 0

NVIDIA-SMI 580.126.09 Driver Version: 580.126.09 CUDA Version:

Bus-Id Disp.A | Volatile Uncorr. ECC Memory-Usage | GPU-Util Compute M.

| MIG M.

6 GPU Name Persistence-M Fan Temp Perf Pwr:Usage/Cap Isaac Sim (VirtualGL) ae NVIDIA GeForce RTX 4090 On 00000000:01:00.0 Off

29¢ P8 3W / 25MiB / 24564MiB | Off | Default | N/A (env_isaaclab) glows@4rmopwl Human-centered Intelligent Systems Lab

## Slide 14: VNC - Linux users

![Slide 14](../Assets/glowsai-walkthrough/page-14.png)

VNC - MAC Users Press Command (23) + K to open Finder's Connect to Server window.

Enter vnc://<host>:<port> and click Connect. When asked, enter the VNC password you previously set.

ID Name Region Status Billing Method Cost Action ins-4rmopwly NVIDIA GeForce RTX 4090 & TW-03 Running Pay-as-you-go 0.350 Credit Release = =

Access Monitor Billing Config Datadrive Hardware Network Group SSH Port 22 VNC Port 5901 VNC Command Service Port

vnc://tw-06.access.glows.ai:26177 ( 26177 @& User sswor glows oO .

@ New Port Forwarding Human-centered Intelligent Systems Lab

## Slide 15: Done

![Slide 15](../Assets/glowsai-walkthrough/page-15.png)

VNC - Linux Users e The GPU instances run a TurboVNC server, so install the TurboVNC viewer instead of TigerVNC, which disconnects immediately.

e Follow the official install guide for the YUM and APT repositories at https://turbovnc.org/Downloads/YUM, or download the .deb/.rpm

package from httos:/github.com/TurboVNC/turbovnc/releases.

e Then connect with /opt/TurboVNC/bin/vncviewer <host>::<port>, using :: before the port number.

/opt/TurboVNC/bin/vncviewer tw-06.access.glows.ai:2617 libjawt.so path: /opt/TurboVNC/java/jre/lib

CConn: connected to host tw-06.access.glows.ai port 26177 CConnection: Server supports RFB protocol version 3.8

CConnection: Using RFB protocol version 3.8 U Standard VNC Authentication [VncAuth] x Human-centered Intelligent Systems Lab

## Slide 16: Conda environment conflicts

![Slide 16](../Assets/glowsai-walkthrough/page-16.png)

TurboVNC: 9ypS5e6dr:1 (glows) [Tight + JPEG 1X Q95 + CL 1]- 70% QQaQsuxr"|ge —& Terminal - glows@4rmo

Terminal - glows@4rmopw ly: ~/Desktop (on 4tmopw ly) v(env isaaclab ri Nov 27 08:32 NVIDIA-SMI 586.12 river Version: 580.126.09 CUDA Version

GPU Name Persistence-F E ( Disp.A Volatile Far Teme F r: Usage Memor Jsage GPU-Util 090000000:01:00.0 Off

25MiB / 24564MiB : Default 3PU Memory Jsage 14MiB Desktops § Human-centered Intelligent Systems Lab

## Slide 17: Conda environment conflicts - example

![Slide 17](../Assets/glowsai-walkthrough/page-17.png)

Conda Environment Conflicts e Before installing or launching the general/simulator environment

(uv environments used in the course project repository), make sure that no other Conda environment is active.

e If your terminal prompt shows an environment name such as (env_isaaclab), run conda deactivate first to avoid potential

conflicts caused by inherited environment variables and Python paths.

Human-centered Intelligent Systems Lab

## Slide 18: Done

![Slide 18](../Assets/glowsai-walkthrough/page-18.png)

Conda Environment Conflicts - Example (env _isaaclab) (env isaaclab) $ cd physical-ai26-course-project/

$ conda deactivate $ make install-sinfj == Import check == isaacsim 5.1.6.6 isaaclab 0.54.3

leisaac 0.4.0 lerobot 0.4.4 simulator 0.3.0 torch 2.7.0+cu128 numpy 1.26.0 torch CUDA: True

Done. Start a simulator shell with: make lLaunch-sim (or: source scripts/sim env.sh) q| pwly: $ make Launch-sim

Simulator environment active: Python 3. il. 18, /home/glows/Desktop/physical-ai26-course-project/.venv-sim/bin/python

(simulator) (env isaaclab) : $ conda deactivate (simulator) : $ I ee Human-centered Intelligent Systems Lab
