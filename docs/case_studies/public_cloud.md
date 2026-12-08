# Case study ADV-10 — Public cloud architectures: AWS, Microsoft Azure, Google Cloud

Status: **DOCUMENTED** (case study, not executed; LinuxForge uses no cloud account and no paid service). Syllabus: cloud computing (SYL p.3). The syllabus asks for the three providers separately, so each gets its own section, followed by a comparison.

## 1. Common concepts
- **Service models:**
  - **IaaS:** virtual machines, block storage, virtual networks; the user manages the guest OS;
  - **PaaS:** managed runtimes and databases;
  - **SaaS:** complete applications;
  - **FaaS / serverless:** see ADV-12.
- **Shared responsibility.** The provider secures the physical facilities, the hypervisor and the managed services. The customer secures the guest OS, its configuration, identities, data and network rules. Every Linux hardening topic in the syllabus (permissions, SSH keys, SELinux, firewalld) is a *customer* responsibility on IaaS. LinuxForge verifies the first two on this host; SELinux and firewalld belong to the disposable VM (class C) and are not verified here.
- **Geography:** **regions** (independent geographic areas) contain **availability zones** (isolated data centres with independent power and network). High availability means spreading instances across zones.
- **Identity first.** Every API call is authenticated and authorised against an identity and access management (IAM) system. Least privilege applies to machine identities as much as to people.

## 2. Amazon Web Services (AWS)
- **Compute:**
  - **EC2** instances on the **Nitro** system: hardware offload cards plus a lightweight KVM-based hypervisor;
  - Auto Scaling groups;
  - **Lambda** (FaaS on Firecracker microVMs);
  - **ECS/EKS** containers, with Fargate for serverless containers.
- **Storage:** **S3** (object storage), **EBS** (block volumes attached to EC2), **EFS** (NFS file system).
- **Networking:** a **VPC** per account and region, with public and private subnets. **Security groups** are stateful, attached to instances. **Network ACLs** are stateless, per subnet. Also Internet and NAT gateways, and Route 53 DNS.
- **Identity:** **IAM** users, roles and policies (JSON). Instances get temporary credentials through an instance role, never through embedded keys.
- **Linux angle:** EC2 images such as Amazon Linux or RHEL-family AMIs; cloud-init configures them at first boot (users, SSH keys, packages).

## 3. Microsoft Azure
- **Organisation.** Resources live in **resource groups** within **subscriptions**, under **management groups**. **Azure Resource Manager (ARM)** is the deployment and control plane, with ARM/Bicep templates.
- **Compute:**
  - **Virtual Machines** and **VM Scale Sets** on the Azure hypervisor (Hyper-V based);
  - **App Service** (PaaS);
  - **Azure Functions** (FaaS);
  - **AKS** (managed Kubernetes).
- **Storage:** **Storage accounts** (Blob, Files, Queues, Tables); **Managed Disks** for VMs.
- **Networking:** **VNets** with subnets; **Network Security Groups** (stateful rules on subnets or NICs); Azure Load Balancer and Application Gateway.
- **Identity:** **Microsoft Entra ID** (formerly Azure AD); role-based access control (RBAC) on scopes; **managed identities** for workloads.
- **Linux angle:** Linux VMs are first-class, and many Azure VMs run Linux. The Azure Linux Agent (waagent) and cloud-init provision them.

## 4. Google Cloud (GCP)
- **Organisation.** Resources belong to **projects**, grouped in folders under an organisation.
- **Compute:**
  - **Compute Engine** VMs (KVM-based) with live migration during host maintenance;
  - managed instance groups;
  - **Cloud Run** (serverless containers);
  - **Cloud Functions**;
  - **GKE** (managed Kubernetes; Kubernetes itself originated at Google, from the Borg lineage).
- **Storage:** **Cloud Storage** (object storage), **Persistent Disk**, Filestore.
- **Networking.** A **VPC network is global**, with regional subnets. This differs from AWS and Azure, where virtual networks are regional. Firewall rules apply to the VPC with target tags or service accounts.
- **Identity:** Cloud IAM roles bound to principals on a resource hierarchy; **service accounts** for workloads.
- **Linux angle:** Container-Optimized OS, and common Linux distribution images. The guest environment agent manages SSH keys (or uses OS Login).

## 5. Side-by-side
| Concern | AWS | Azure | Google Cloud |
|---|---|---|---|
| Unit of organisation | Account (+ Organizations) | Subscription / resource group | Project (+ folders) |
| Virtual network scope | Regional VPC | Regional VNet | **Global** VPC, regional subnets |
| Instance firewall | Security groups (stateful) | NSGs (stateful) | VPC firewall rules (stateful) |
| Workload identity | IAM roles (instance profile) | Managed identities | Service accounts |
| Object storage | S3 | Blob Storage | Cloud Storage |
| Managed Kubernetes | EKS | AKS | GKE |
| FaaS | Lambda | Functions | Cloud Functions / Cloud Run functions |

## 6. Relation to LinuxForge
The same skills apply on every provider, inside the guest:

- users and groups (EXP-011);
- permissions (EXP-009/010);
- SSH key-only login (EXP-033);
- web and DB services over TLS (EXP-034/035).

What changes is the layer above the guest: IAM, provider firewalls and managed services. LinuxForge does not touch any cloud. Its default lab publishes ports on 127.0.0.1 only, so nothing in this project is reachable from another machine, which is the local analogue of "no public IP, no open security group".

## 7. Review questions
1. Under the shared-responsibility model, who patches the kernel of an IaaS VM, and who patches the kernel under a FaaS function?
2. Why are instance roles, managed identities and service accounts safer than API keys stored on a VM?
3. What practical difference does a global VPC (GCP) make compared with regional VPCs and VNets?
4. A security group allows port 22 from 0.0.0.0/0, but sshd accepts keys only. Which risks remain?
