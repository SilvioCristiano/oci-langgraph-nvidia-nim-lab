# OCI LangGraph + NVIDIA NIM Lab

**Turn an enterprise AI agent idea into a Kubernetes demonstration without waiting for dedicated GPU capacity in your OCI environment.**

This lab runs FastAPI, LangGraph, and Python tools on CPU workers in Oracle Kubernetes Engine (OKE), while a model accessed through the **[NVIDIA API Catalog](https://build.nvidia.com/)** handles inference. It separates the application that coordinates work from the infrastructure that runs the model.

Start validating the workflow now. Use what you learn to plan the application, evaluate its business value, and size hosted or private GPU-backed inference on OCI.

![OCI, OKE, LangGraph, and NVIDIA NIM architecture](docs/images/architecture.png)

## Why this is more than a model demo

Enterprise agents need to connect reasoning with useful work. This demonstration connects the full request path: **client → OCI Load Balancer → FastAPI/LangGraph on OKE → registered Python tool → NVIDIA inference → response**.

A model can request a function, but the application executes that function inside its own environment. The included service-health tool returns synthetic data so readers can understand the mechanics before connecting approved enterprise systems. This is a foundation for an enterprise architecture, with further engineering required for production.

For engineers, it provides a concrete integration pattern. For sponsors, it creates an opportunity to evaluate a workflow before committing to dedicated inference capacity. For an OCI/NVIDIA project, it establishes an application layer from which to evaluate private NVIDIA NIM and GPU infrastructure.

## Implement the supplied six-phase recipe

**[Open the complete step-by-step guide in English](docs/LAB_GUIDE.md)** · **[Read the original Portuguese recipe](docs/ORIGINAL_GUIDE.pt-BR.md)**

The guide follows the supplied material all the way through the live CLI demonstration:

1. Create the VCN with NAT Gateway.
2. Provision the CPU-only OKE cluster.
3. Prepare the private OCIR repository and auth token.
4. Write the application, build the image, and push it to OCIR.
5. Configure kubectl, create Secrets, and deploy the agent and Load Balancer.
6. Test through the Load Balancer and inspect pod logs, with a port-forward alternative.

The Portuguese source preserves the original steps and code, with account/credential examples masked. The English version retains the original code blocks and API names. Read [execution notes](docs/EXECUTION_NOTES.md) before running it: they identify a required LangGraph routing correction and environment assumptions separately from the original recipe.

A [maintained implementation companion](docs/IMPLEMENTATION_NOTES.md) explains the separate deployment path using the source files at this repository's root.

## Technology value: what engineers gain

### Separate orchestration from inference

HTTP handling, graph state, routing, and tool execution run on CPU workers. Inference is consumed through an API. Teams can plan application replicas separately from model throughput and measure which layer constrains latency, concurrency, or cost.

The lab does not eliminate GPUs: the hosted provider supplies the inference infrastructure. It removes the requirement to provision a dedicated GPU pool in your OCI account before testing the agent workflow. Horizontal scaling still requires load testing; durable conversations require an appropriate external state design.

### Make the model-to-tool boundary explicit

LangGraph expresses a cycle: call the model, route to a registered tool when requested, return the result to the model, and produce an answer. This gives engineers a clear place to add validation, bounded retries, approval steps, and execution traces.

The application owns its tool implementations and credentials. The external model receives no direct database connection or OCI control-plane access. Prompts and tool results can still leave the environment, so real integrations need authorization, input validation, least-privilege credentials, and output filtering. Explicit graph control does not make model decisions deterministic.

### Reuse familiar cloud operations

OCIR, Kubernetes Deployments, Secrets, resource limits, health probes, and the OCI Load Balancer place the agent in a familiar application lifecycle. Platform and SRE teams can extend existing Kubernetes practices instead of starting with a separate application platform.

CI/CD, comprehensive observability, OCI Vault integration, durable state, and full auditing are extension projects. They are not implemented merely by deploying this lab.

### Build a path toward private NVIDIA NIM

The hosted catalog lets developers begin integration before dedicated inference infrastructure is ready. A later phase can evaluate a compatible private NIM on supported OCI GPU capacity, retaining much of the application structure and tool logic.

Changing the client endpoint is one part of that transition. Model/tool compatibility, authentication, GPU sizing, licensing, networking, performance, and operations also need validation. This reduces application coupling; it does not guarantee zero migration effort or complete provider independence. See [NVIDIA NIM for Developers](https://developer.nvidia.com/nim).

## Business value: what decision-makers can evaluate

| Business objective | Practical value | Evidence to collect |
| --- | --- | --- |
| Faster project validation | Begin an approved pilot while dedicated GPU capacity is evaluated separately. | Time to first working workflow and integration effort. |
| Investment discipline | Validate demand and usefulness before committing to dedicated inference capacity. | Cost per successful task, demand patterns, and total operating cost. |
| Operational efficiency | Test whether the agent shortens a repeatable information-gathering task. | Human effort saved, task completion rate, and correction rate. |
| Governance | Keep tool execution and credentials under application control. | Allowed actions, external data flows, authorization, and audit coverage. |
| Deployment choice | Evaluate private inference when requirements justify it. | Quality, latency, throughput, utilization, and data-handling requirements. |

**The economic argument is to learn before committing capacity.** Hosted access can suit experimentation or intermittent demand; private GPU infrastructure can suit other utilization, latency, control, or policy requirements. Compare both using actual workload measurements, service terms, staffing, support, and availability needs. Neither option is universally cheaper.

## Projects this pattern can help unlock

These are opportunities to extend the architecture; the included tool implements only a simulated health check.

| Project | First useful pilot | Possible evolution on OCI and NVIDIA |
| --- | --- | --- |
| Operations assistant | Summarize approved service-health queries. | Add observability tools, evidence links, and human-approved remediation. |
| Internal support copilot | Retrieve approved troubleshooting information. | Add enterprise search, scoped tools, and outcome evaluation. |
| Business workflow assistant | Answer a constrained question through a read-only enterprise API. | Add role-based access and approval gates before introducing write actions. |
| Private inference evaluation | Compare hosted access with a compatible private model endpoint. | Benchmark NVIDIA NIM on OCI GPUs for quality, throughput, latency, and total cost. |

OCI supplies the application and integration environment; NVIDIA supplies inference technology that the application can consume. GPU infrastructure can be planned alongside the pilot or introduced after the workload is understood. Private inference can support data-control objectives, but sovereignty and compliance require an end-to-end design and review.

## From demonstration to an enterprise project

| Stage | Main question | Outcome |
| --- | --- | --- |
| Reproduce the lab | Can the model/tool loop run on OKE? | A working synthetic demonstration. |
| Validate a use case | Does the workflow solve a specific task? | A limited pilot with approved data and measurable success criteria. |
| Evaluate inference | Which deployment fits the workload and policies? | A hosted/private comparison, including an OCI GPU/NIM option where appropriate. |
| Engineer production | Can it operate securely, reliably, and economically? | Authentication, authorization, TLS, quotas, secret management, evaluations, tracing, recovery, and an operating plan. |

**Demo message:** “Build and validate enterprise agent workflows on OCI Kubernetes today, use NVIDIA-hosted inference to get started, and use real workload evidence to plan private NVIDIA NIM on OCI GPUs when the business case and requirements call for it.”

## NVIDIA API Catalog: where to start

Visit **[build.nvidia.com — NVIDIA API Catalog](https://build.nvidia.com/)** to explore models, inspect hosted API examples, and obtain access using your NVIDIA account. Choose an available tool-capable model and keep its API key outside Git.

The catalog is the developer entry point. `integrate.api.nvidia.com` is the hosted API hostname used in the recipe; a private NIM has its own endpoint. Confirm account terms, quotas, permitted use, and model availability before implementation.

## Files and implementation scope

- [Original six-phase guide in English](docs/LAB_GUIDE.md) and [Portuguese source](docs/ORIGINAL_GUIDE.pt-BR.md).
- [Execution notes](docs/EXECUTION_NOTES.md): corrections and prerequisites for that recipe.
- [Maintained companion](docs/IMPLEMENTATION_NOTES.md): root `app.py`, `Dockerfile`, `k8s/`, and `scripts/` deployment path.
- [Data-handling notes](docs/SECURITY.md) and [validation scope](docs/VALIDATION.md).

The original recipe creates its own `/invocar` application with `pergunta` and uses a public Load Balancer. The maintained root application uses `/invoke` with `question`, bounded graph execution, and ClusterIP/port forwarding by default. Follow one complete path; do not mix the applications, payloads, or manifests.

The diagram illustrates the Load Balancer path. Its dashed GPU pool is a future option, not a provisioned component; private NIM traffic would use internal networking rather than the external NAT route. The sample does not implement real OCI health queries, OCI Vault integration, or a private GPU deployment.

OCI infrastructure and inference access can incur charges. This lab does not promise free operation or production readiness. Local mocked tests validate the maintained application's mechanics, not a real OCI rollout or live NVIDIA inference.

## Official references

- **[NVIDIA API Catalog — explore and try NIM APIs](https://build.nvidia.com/)**
- **[NVIDIA NIM for Developers](https://developer.nvidia.com/nim)**
- [LangChain: ChatNVIDIA API reference](https://reference.langchain.com/python/langchain-nvidia-ai-endpoints/chat_models/ChatNVIDIA)
- [Oracle: Cloud Shell and container tooling](https://docs.oracle.com/en-us/iaas/Content/API/Concepts/cloudshellintro.htm)
- [Oracle: OKE networking requirements](https://docs.oracle.com/en-us/iaas/Content/ContEng/Concepts/contengnetworkconfig.htm)
- [Oracle: custom cluster creation](https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengcreatingclusterusingoke_topic-Using_the_Console_to_create_a_Custom_Cluster_with_Explicitly_Defined_Settings.htm)
- [Oracle: Load Balancer annotations](https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengcreatingloadbalancer_topic-Summaryofannotations.htm)

Architecture illustration supplied for this lab. Product names and logos belong to their respective owners; their appearance does not imply endorsement.
