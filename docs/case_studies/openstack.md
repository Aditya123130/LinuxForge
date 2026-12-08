# Case study ADV-11 — OpenStack: components and private-cloud use cases

Status: **DOCUMENTED** (case study, not executed). Syllabus: cloud computing / private cloud (SYL p.3).

## 1. What OpenStack is
OpenStack is an open-source cloud platform. It turns pools of servers, storage and network equipment into an IaaS cloud with self-service APIs, and is typically deployed on Linux hosts. The project releases on a regular cycle under alphabetical code names. It is governed by the OpenInfra Foundation.

## 2. Core services
| Service | Project | Role |
|---|---|---|
| Identity | **Keystone** | Authentication (users, application credentials, federation), service catalogue, projects/domains, role assignments, tokens |
| Compute | **Nova** | Schedules and manages VM instances. `nova-compute` on each hypervisor host drives libvirt/KVM (most common) or other drivers. Placement tracks resource inventory |
| Networking | **Neutron** | Virtual networks, subnets, routers, floating IPs, **security groups**. Implemented with Open vSwitch or OVN, or Linux bridge, plus network namespaces on the hosts |
| Image | **Glance** | VM image registry (qcow2, raw), image metadata |
| Block storage | **Cinder** | Persistent volumes (back ends such as LVM/iSCSI or Ceph RBD), snapshots |
| Object storage | **Swift** | S3-like object store with replication or erasure coding (Ceph RGW is a common alternative) |
| Dashboard | **Horizon** | Web UI over the APIs |
| Orchestration | **Heat** | Templates (HOT) that create stacks of resources |
| Others | Octavia (load balancer), Designate (DNS), Barbican (secrets), Ironic (bare metal), Magnum (container orchestration clusters) | Optional |

## 3. How a VM gets created (control flow)
1. The client authenticates to **Keystone** and gets a token plus the service catalogue.
2. `openstack server create` calls the **Nova API**. Nova asks **Placement** for candidate hosts, and the scheduler filters and weighs them.
3. On the chosen host, `nova-compute` fetches the image from **Glance** and asks **Neutron** for a port (MAC, IP, security groups). It may attach a **Cinder** volume.
4. libvirt starts a KVM/QEMU guest. Neutron wires its tap device into the virtual switch.
5. A metadata service and cloud-init in the guest inject SSH keys and configuration.

Every step uses Linux mechanisms that LinuxForge covers or explains:

- KVM/QEMU (Rocky VM qualification);
- network namespaces and bridges (class C; VM only in LinuxForge);
- iptables or nftables security groups (compare with firewalld, EXP-051/052: class C VM work, NOT_STARTED);
- LVM-backed volumes (storage experiments that need owner authorization).

## 4. Deployment and operations
- **Deployment tools:** Kolla-Ansible (containers), OpenStack-Ansible, and TripleO in older RHEL OSP versions. DevStack is for development only, never production.
- **Typical topology:** controller nodes (APIs, database, message queue such as RabbitMQ), compute nodes, network nodes or distributed OVN, and storage nodes.
- **Operations:** upgrades across releases are the hardest part of running OpenStack.

## 5. Private-cloud use cases
- **Data sovereignty and compliance:** data and control plane stay on premises.
- **Telecom NFV:** virtual network functions with SR-IOV, DPDK and CPU pinning; OpenStack has been widely used by telecom operators.
- **Research and education clouds:** self-service VMs for many users with quotas per project.
- **Cost at steady, high utilisation:** this can favour owned hardware over public cloud. OpenStack carries significant operational cost, so this must be assessed per case and is not a general claim.
- **Hybrid:** consistent APIs on premises, with bursting or DR to public clouds.

## 6. Comparison with public clouds
| Concept | OpenStack | AWS analogue |
|---|---|---|
| Keystone project | Tenant boundary | AWS account |
| Nova instance | VM | EC2 instance |
| Neutron security group | Stateful port filter | Security group |
| Cinder volume | Block volume | EBS |
| Swift | Object store | S3 |
| Heat | IaC templates | CloudFormation |

## 7. Review questions
1. Which OpenStack service would you query to learn which endpoints exist, and why must it be highly available?
2. How do Neutron security groups relate to the Linux packet-filtering mechanisms on a compute node?
3. Why is DevStack unsuitable for production?
4. Name two workloads for which a private OpenStack cloud is a better fit than a public cloud, and one for which it is worse.
