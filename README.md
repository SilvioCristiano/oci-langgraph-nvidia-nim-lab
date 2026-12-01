# OCI LangGraph + NVIDIA NIM Lab

Run a tool-using AI agent on CPU-based Oracle Kubernetes Engine (OKE) workers, with inference provided by the hosted NVIDIA API Catalog. This hands-on lab connects FastAPI, LangGraph, OCIR, and OKE from infrastructure setup to an API demonstration.

![OCI, OKE, LangGraph, and NVIDIA NIM architecture](docs/images/architecture.png)

## What this demonstrates

A client sends a question to FastAPI. LangGraph asks a tool-capable NVIDIA model what to do, executes an allowlisted Python tool inside the application, then returns the model's final answer. The included service-health tool uses **synthetic data**: it does not query OCI or a real database.

The diagram shows the optional Load Balancer route. The default deployment uses ClusterIP and port forwarding for a private demonstration. The dashed GPU pool is a future option, not something provisioned by this repository; a private NIM would be reached through internal networking rather than the external NAT path.

## Technology value

| Capability | Why it matters |
| --- | --- |
| CPU orchestration, remote inference | Run graph state and tools on ordinary OKE workers without a dedicated GPU for the application. |
| Explicit tool loop | Inspect the transition from model to tool and back; constrain calls to registered functions. |
| Kubernetes packaging | Use container images, resource limits, health probes, and multiple replicas. |
| Configurable inference endpoint | Evaluate hosted and private NIM deployments through the same client integration, subject to model and tool-calling compatibility. |
| Local tool execution | Internal API credentials can remain in the application environment; the model receives only the messages and tool results deliberately sent to it. |

## Business value

- **Faster experimentation:** validate an agent workflow using an existing CPU cluster before evaluating dedicated GPU capacity.
- **More informed spending:** measure request volume, latency, quality, and inference usage before selecting hosted inference or self-hosting.
- **A familiar operating model:** reuse Kubernetes deployment practices and the team's existing platform knowledge.
- **A path to private inference:** assess private NIM when data policies, capacity, or latency justify it; validate the new deployment rather than assuming an automatic migration.

This is an educational lab, not a production-ready platform or a promise of free operation. OKE workers, storage, NAT, registry, Load Balancers, and hosted inference can incur charges. NVIDIA access, credits, quotas, and model availability depend on your account and current service terms.

## Start here

1. Follow the [end-to-end deployment guide](docs/LAB_GUIDE.md).
2. Review the [data-handling and publication notes](docs/SECURITY.md).
3. See [validation and scope](docs/VALIDATION.md) for what has and has not been tested.

## Repository layout

```text
app.py                    FastAPI application and LangGraph tool loop
requirements.txt          Lab dependency baseline
Dockerfile                Non-root Python container
k8s/deployment.yaml       Deployment template (no account identifiers)
k8s/service.yaml          ClusterIP service
k8s/loadbalancer.yaml      Optional OCI public Load Balancer
scripts/create-secrets.py  Interactive credential setup; no secret files
scripts/render-deploy.py   Render a local deployment from IMAGE_URI
scripts/check-publication.py  Scan publishable files for sensitive patterns
```

## References

- [Oracle: Cloud Shell and its container tooling](https://docs.oracle.com/en-us/iaas/Content/API/Concepts/cloudshellintro.htm)
- [Oracle: OKE networking requirements](https://docs.oracle.com/en-us/iaas/Content/ContEng/Concepts/contengnetworkconfig.htm)
- [Oracle: custom cluster creation](https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengcreatingclusterusingoke_topic-Using_the_Console_to_create_a_Custom_Cluster_with_Explicitly_Defined_Settings.htm)
- [Oracle: Load Balancer annotations](https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengcreatingloadbalancer_topic-Summaryofannotations.htm)
- [LangChain: ChatNVIDIA API reference](https://reference.langchain.com/python/langchain-nvidia-ai-endpoints/chat_models/ChatNVIDIA)

Architecture illustration supplied for this lab. Product names and logos belong to their respective owners; their appearance does not imply endorsement.
