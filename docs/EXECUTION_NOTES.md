# Execution notes for the supplied recipe

The original recipe is preserved separately from these notes. These are the adjustments and limits to review before implementing it.

## 1. Correct the LangGraph tool route

The recipe names its tool node `ferramentas`, whereas `tools_condition` returns `tools` or `__end__`. Replace its conditional-edge line with this explicit mapping:

```python
workflow.add_conditional_edges(
    "agente",
    tools_condition,
    {"tools": "ferramentas", "__end__": "__end__"},
)
```

Without this correction, the default route does not match the named tool node. The maintained root `app.py` uses a node called `tools` and does not need this mapping.

## 2. Choose a consistent OCI network workflow

Use Custom create to reuse the Phase 1 VCN. Quick create may create another VCN. Review worker/pod/API subnets, DNS, NAT routes, registry access, NSGs, and Load Balancer subnet settings using the linked Oracle documentation. A generic VCN wizard alone does not complete OKE networking.

## 3. Check container tooling and model availability

Cloud Shell does not guarantee an installed Docker Engine. Use its supported Podman workflow or build on an approved Docker host. Match the image architecture to the workers. Check the named model and tool-calling support in the [NVIDIA API Catalog](https://build.nvidia.com/) before running the recipe; model availability can change. The source's pinned package versions and Kubernetes versions require review for current use.

## 4. Keep actual account values out of files and shell history

All placeholders in the source are intentionally nonfunctional. Use Bash hidden prompts for the original environment variables:

```bash
read -r -s -p 'OCIR hostname (hidden): ' OCIR_REGION; printf '\n'
read -r -s -p 'Tenancy namespace (hidden): ' TENANCY_NS; printf '\n'
read -r -s -p 'OCI login identity, excluding namespace (hidden): ' OCI_USER; printf '\n'
read -r -s -p 'OCI auth token (hidden): ' AUTH_TOKEN; printf '\n'
export OCIR_REGION TENANCY_NS OCI_USER AUTH_TOKEN
export IMAGE_URI="${OCIR_REGION}/${TENANCY_NS}/langgraph-nim:v1"
```

Do not enable shell tracing. Do not save populated commands, rendered `deploy.yaml`, registry config, or kubeconfig in Git. The original `--docker-password` and `--from-literal` patterns can expose secret values to local process inspection. For the maintained application, prefer `scripts/create-secrets.py`, which sends Secrets over stdin. Unset temporary credential variables after use.

## 5. Interpret the demonstration accurately

The original tool returns hardcoded strings. The question requests tool use but does not force it. The original request/response logs do not trace individual graph transitions. Kubernetes probes show process health; they do not verify NVIDIA availability. Temperature zero does not make model outputs deterministic. Add explicit instrumentation and evaluation when moving beyond the lab.

Kubernetes Secrets and the optional Load Balancer are demonstrated; OCI Vault integration, CI/CD, durable state, complete audit trails, fine-grained tool authorization, and a private GPU NIM are extension projects, not completed lab capabilities. Model requests can contain prompts and tool outputs even though the model has no direct database connection.

## 6. Keep the two implementations separate

| Path | Application behavior |
| --- | --- |
| Original six-phase recipe | Creates files in `~/oke-nim-demo`; Portuguese identifiers; `POST /invocar` with `pergunta`; public Load Balancer first. |
| Maintained repository companion | Uses root `app.py`, `k8s/`, and `scripts/`; `POST /invoke` with `question`; ClusterIP and port forwarding first. |

Choose one complete path. Do not mix one path's request payload, application, or manifests with the other. See [the maintained companion](IMPLEMENTATION_NOTES.md) for the second path.
