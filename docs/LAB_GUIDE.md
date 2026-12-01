# End-to-end implementation: the original six-phase recipe

This English rendering follows the supplied recipe from OCI provisioning through the live CLI demonstration, including all original code blocks. Code identifiers and the request fields remain in Portuguese so the recipe is internally consistent. Account/credential examples are masked.

Read the [execution notes](EXECUTION_NOTES.md) before running commands: the original recipe contains a LangGraph routing issue and environment assumptions that need attention. The [original Portuguese recipe](ORIGINAL_GUIDE.pt-BR.md) is available for direct comparison. The repository's maintained `/invoke` application is a separate implementation; this recipe creates its own `/invocar` application in `~/oke-nim-demo`.

## Phase 1: Create the VCN with a NAT Gateway

OKE workers and pods need private networking with outbound access to `integrate.api.nvidia.com` through a NAT Gateway. The recipe uses a public subnet for the Load Balancer.

1. In OCI Console, open **Networking → Virtual Cloud Networks**.
2. Select the lab compartment and click **Start VCN Wizard**.
3. Choose **Create VCN with Internet Connectivity**.
4. Set the VCN name to `vcn-oke-nim`, select your lab compartment, and review the example CIDRs: VCN `10.0.0.0/16`, public subnet `10.0.0.0/24`, private subnet `10.0.1.0/24`. These are illustrative private address ranges.
5. Click **Next**, then **Create**.

**Verification:** inspect the VCN, Internet Gateway, NAT Gateway, Service Gateway, and route tables. Confirm the NAT Gateway is **Available**. Verify that OKE-specific subnet and security requirements are satisfied; see the execution notes.

![VCN and NAT Gateway](images/1.png)

## Phase 2: Provision the OKE cluster without GPU workers

1. Open **Developer Services → Kubernetes Clusters (OKE)**.
2. Check the compartment and click **Create cluster**.
3. The original recipe chooses **Quick create**, then **Submit**. Quick create can provision its own network; use **Custom create** if you intend to reuse the VCN from Phase 1.
4. Configure the original example:
   - Name: `oke-lab-nim`.
   - Kubernetes version: the currently supported recommended version. The source's `v1.31.x` / `v1.32.x` values are historical examples.
   - Kubernetes API endpoint: **Public endpoint**, with access controlled by policy and network rules.
   - Node type: **Managed**; workers: **Private workers**.
   - CPU shape: an available approved shape such as `VM.Standard.E4.Flex` or `VM.Standard.A1.Flex`; example sizing: **2 OCPUs**, **16 GB RAM**, **2 nodes**.
5. Click **Next**, review, and create the cluster.

**Verification:** wait for the cluster and node pool to become **Active**, with two **Ready** workers. The source estimates 7–10 minutes; actual time depends on capacity and configuration. No free-cost guarantee is implied.

![OKE cluster](images/2.png)

## Phase 3: Prepare OCIR and the access token

1. Open **Developer Services → Containers & Artifacts → Container Registry**.
2. Create a **Private** repository named `langgraph-nim`.
3. Obtain your tenancy namespace from the registry page. Keep it local; `<TENANCY_NAMESPACE>` is a placeholder.
4. Open **My profile → Auth Tokens → Generate token**.
5. Enter a generic description such as `token-oke-lab`, generate the token, and store it immediately in an approved secret manager.

**Verification:** have the namespace, region's OCIR hostname, full registry login username, and auth token available locally. The source mentions `gru` and `vcp` as region examples. Use your region's actual registry endpoint.

![OCIR repository](images/3.png)

## Phase 4: Write the code and build the image through the CLI

Open **OCI Cloud Shell** using the **`>_`** icon. Verify the available OCI CLI, kubectl, Git, and container tooling. The source uses Docker commands; current Cloud Shell environments may provide Podman instead. Use an approved compatible build environment as explained in the execution notes.

### 1. Create the project directory


```bash
mkdir -p ~/oke-nim-demo && cd ~/oke-nim-demo

```

### 2. Create requirements.txt

These are the dependency versions in the supplied recipe, not a current production certification.


```bash
cat << 'EOF' > requirements.txt
fastapi==0.115.6
uvicorn==0.34.0
langgraph==0.2.60
langchain-core==0.3.28
langchain-nvidia-ai-endpoints==0.3.7
EOF

```

### 3. Create the agent application (app.py)

The service-health function returns a fixed demonstration inventory; it does not query real OCI services. The code below preserves the original tool names, `/invocar` route, `pergunta` input, and `resposta` output. Apply the routing correction in the execution notes before running it.


```bash
cat << 'EOF' > app.py
import os
from typing import Annotated, TypedDict
from fastapi import FastAPI
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

app = FastAPI(title="LangGraph + NVIDIA NIM Agent on OKE")

@tool
def verificar_saude_servicos(ambiente: str) -> str:
    """Consulta o status operacional dos microsserviços internos no cluster OKE."""
    dados = {
        "producao": "OKE Active | OCI Load Balancer OK | Autonomous DB 26ai Online",
        "homologacao": "OKE Active | Latência média 14ms | Cache Redis Online"
    }
    return dados.get(ambiente.lower(), "Ambiente não encontrado no inventário.")

tools = [verificar_saude_servicos]

# A base_url padrão aponta para o NVIDIA NIM API Catalog.
# Em produção com GPU no OKE, basta apontar base_url para o serviço interno do NIM.
llm = ChatNVIDIA(
    model="meta/llama-3.1-70b-instruct",
    temperature=0
).bind_tools(tools)

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

def no_agente(state: AgentState):
    resposta = llm.invoke(state["messages"])
    return {"messages": [resposta]}

workflow = StateGraph(AgentState)
workflow.add_node("agente", no_agente)
workflow.add_node("ferramentas", ToolNode(tools))

workflow.add_edge(START, "agente")
workflow.add_conditional_edges("agente", tools_condition)
workflow.add_edge("ferramentas", "agente")

grafo = workflow.compile()

class ConsultaRequest(BaseModel):
    pergunta: str

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/invocar")
def invocar(req: ConsultaRequest):
    print(f"[INFO] Recebida pergunta: {req.pergunta}", flush=True)
    resultado = grafo.invoke({"messages": [HumanMessage(content=req.pergunta)]})
    resposta_final = resultado["messages"][-1].content
    print(f"[INFO] Resposta gerada com sucesso.", flush=True)
    return {"resposta": resposta_final}
EOF

```

### 4. Create the Dockerfile


```bash
cat << 'EOF' > Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

```

### 5. Build and push to OCIR

Replace placeholders locally. Use `linux/amd64` for AMD/Intel workers or `linux/arm64` for Ampere workers. `<OCI_LOGIN_USERNAME>` is the identity portion expected by your tenancy; the command prefixes it with the tenancy namespace.

The original commands below show assignments for clarity. Enter actual credentials through hidden prompts instead of writing real tokens or usernames into shell history. See the execution notes for the exact prompt pattern.


```bash
export OCIR_REGION="gru.ocir.io"
export TENANCY_NS="<TENANCY_NAMESPACE>"
export OCI_USER="<OCI_LOGIN_USERNAME>"
export AUTH_TOKEN="<OCI_AUTH_TOKEN>"
export IMAGE_URI="${OCIR_REGION}/${TENANCY_NS}/langgraph-nim:v1"

echo "${AUTH_TOKEN}" | docker login ${OCIR_REGION} -u "${TENANCY_NS}/${OCI_USER}" --password-stdin

docker build --platform linux/amd64 -t ${IMAGE_URI} .
docker push ${IMAGE_URI}

```

**Verification:** the push completes and prints the image digest. Keep registry paths and account metadata out of public screenshots.

## Phase 5: Deploy on OKE with kubectl

### 1. Configure cluster access

On the `oke-lab-nim` cluster page, choose **Access Cluster → Cloud Shell Access** and follow the command generated for your cluster. This source example keeps the cluster ID masked; use the endpoint type and region appropriate for your environment.


```bash
oci ce cluster create-kubeconfig --cluster-id <CLUSTER_OCID> --file $HOME/.kube/config --region sa-saopaulo-1 --token-version 2.0.0 --kube-endpoint PUBLIC_ENDPOINT

```

**Verification:** `kubectl get nodes` shows the two workers as **Ready**. Review this output privately because node names and addresses may identify your environment.

### 2. Create the namespace and Secrets

Get your API key from the [NVIDIA API Catalog](https://build.nvidia.com/). Access, quotas, available models, and terms depend on your NVIDIA account. Substitute values locally; never commit a populated version of these commands. The source pattern passes secret values as command arguments; the maintained companion provides a stdin-based helper instead.


```bash
kubectl create namespace ai-agents

kubectl create secret docker-registry ocir-secret \
  --namespace ai-agents \
  --docker-server=${OCIR_REGION} \
  --docker-username="${TENANCY_NS}/${OCI_USER}" \
  --docker-password="${AUTH_TOKEN}"

kubectl create secret generic nim-api-secret \
  --namespace ai-agents \
  --from-literal=NVIDIA_API_KEY="<NVIDIA_API_KEY>"

```

**Verification:** `kubectl get secrets -n ai-agents` lists `ocir-secret` and `nim-api-secret`. Do not print or record their values.

### 3. Generate and apply deploy.yaml

This is the original two-replica Deployment and public OCI Load Balancer Service. It includes image pull credentials, the NVIDIA key Secret, CPU/memory limits, and health probes. The rendered `deploy.yaml` contains your image registry path; keep it out of Git. Restrict network access to this unauthenticated demonstration API.


```bash
cat << EOF > deploy.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: langgraph-nim-agent
  namespace: ai-agents
spec:
  replicas: 2
  selector:
    matchLabels:
      app: langgraph-nim-agent
  template:
    metadata:
      labels:
        app: langgraph-nim-agent
    spec:
      imagePullSecrets:
        - name: ocir-secret
      containers:
        - name: agent
          image: ${IMAGE_URI}
          ports:
            - containerPort: 8000
          envFrom:
            - secretRef:
                name: nim-api-secret
          resources:
            requests:
              cpu: "250m"
              memory: "512Mi"
            limits:
              cpu: "1000m"
              memory: "1Gi"
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 10
            periodSeconds: 15
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 5
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: langgraph-nim-service
  namespace: ai-agents
  annotations:
    oci.oraclecloud.com/load-balancer-type: "lb"
    service.beta.kubernetes.io/oci-load-balancer-shape: "flexible"
    service.beta.kubernetes.io/oci-load-balancer-shape-flex-min: "10"
    service.beta.kubernetes.io/oci-load-balancer-shape-flex-max: "10"
spec:
  type: LoadBalancer
  selector:
    app: langgraph-nim-agent
  ports:
    - protocol: TCP
      port: 80
      targetPort: 8000
EOF

kubectl apply -f deploy.yaml

```

**Verification:** run `kubectl get pods,svc -n ai-agents -w`. Wait for both pods to show `1/1 Running` and the service to receive an external address. Press `Ctrl+C` to stop watching.

![NIM application deployment](images/4.png)

## Phase 6: Run the live CLI demonstration

### 1. Show the infrastructure running on OKE


```bash
kubectl get nodes
kubectl get pods,svc -n ai-agents

```

### 2. Send the service-health question through the Load Balancer


```bash
export LB_IP=$(kubectl get svc langgraph-nim-service -n ai-agents -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

curl -s -X POST http://${LB_IP}/invocar \
  -H "Content-Type: application/json" \
  -d '{"pergunta": "Consulte a saúde dos serviços no ambiente de producao e me dê um resumo."}' | python3 -m json.tool

```

The prompt asks the model to call the tool; it does not guarantee tool invocation. Successful HTTP output alone does not prove a real OCI health check, because the tool uses synthetic data.

### 3. Show the application logs


```bash
kubectl logs -l app=langgraph-nim-agent -n ai-agents --tail=20

```

The original log messages confirm request processing but do not independently prove tool execution. The maintained application includes an explicit tool-execution log event. Hide usernames, resource identifiers, endpoints, and other account metadata in recordings.

**Private access alternative from the supplied recipe:** if company policy prevents public Load Balancers, change `type: LoadBalancer` to `type: ClusterIP` in the generated manifest and run:

```bash
kubectl port-forward svc/langgraph-nim-service 8080:80 -n ai-agents &
```

Test through `http://localhost:8080/invocar` from the forwarding host. Stop the forwarding job when finished. Remove dedicated lab resources and revoke temporary tokens after the demonstration; do not delete shared infrastructure.
