# Original six-phase implementation recipe (Portuguese)

This is the supplied implementation recipe, preserved in its original language and order. Only account/credential examples were replaced with explicit placeholders. The original code and commands are retained for traceability; read [execution notes](EXECUTION_NOTES.md) before running them. This recipe builds its own `app.py` with `/invocar`, independently of the maintained repository application with `/invoke`.

---

Abaixo está o guia completo, ponta a ponta, desde o provisionamento da infraestrutura no Console do OCI até o deploy e o teste ao vivo via CLI (usando o **OCI Cloud Shell**, que já traz `oci`, `kubectl`, `docker` e `git` configurados, facilitando a gravação do vídeo).

---

### Fase 1: Criar a Rede Virtual (VCN) com NAT Gateway

O OKE precisa de sub-redes privadas para os *Worker Nodes* e *Pods* com saída para a internet via **NAT Gateway** (para alcançar `integrate.api.nvidia.com`) e sub-rede pública para o **Load Balancer**.

1. No Console do OCI, abra o menu superior esquerdo (**☰**) $\rightarrow$ **Networking** $\rightarrow$ **Virtual Cloud Networks**.
2. Selecione o seu **Compartment** no menu lateral esquerdo e clique em **Start VCN Wizard**.
3. Marque **Create VCN with Internet Connectivity** e clique em **Start VCN Wizard**.
4. Preencha:
* **VCN Name:** `vcn-oke-nim`
* **Compartment:** *(seu compartment de laboratório)*
* Mantenha os blocos CIDR padrão (`10.0.0.0/16`, Public Subnet `10.0.0.0/24`, Private Subnet `10.0.1.0/24`).


5. Clique em **Next** e depois em **Create**.

* *Verificação:* O wizard cria automaticamente a VCN, o *Internet Gateway*, o *NAT Gateway*, o *Service Gateway* e as *Route Tables*. Clique em **View VCN** e confirme que **NAT Gateway** está com status **Available**.
  
![VCN](docs/images/1.png)
---

### Fase 2: Provisionar o Cluster OKE (Sem GPU)

1. Abra o menu (**☰**) $\rightarrow$ **Developer Services** $\rightarrow$ **Kubernetes Clusters (OKE)**.
2. Verifique o *Compartment* e clique em **Create cluster**.
3. Escolha **Quick create** e clique em **Submit**.
4. Configure os parâmetros principais:
* **Name:** `oke-lab-nim`
* **Kubernetes version:** mantenha a versão padrão recomendada (ex.: `v1.31.x` ou `v1.32.x`).
* **Kubernetes API endpoint:** escolha **Public endpoint** (facilita o acesso direto via Cloud Shell).
* **Node type:** **Managed**
* **Worker nodes:** **Private workers** (eles usarão a *Private Subnet* com saída pelo NAT Gateway).
* **Shape:** selecione um shape de CPU padrão disponível na sua tenancy (ex.: **VM.Standard.E4.Flex** ou **VM.Standard.A1.Flex** com **2 OCPUs** e **16 GB de RAM**).
* **Node count:** `2`


5. Clique em **Next**, revise o resumo e clique em **Create cluster**.

* *Verificação:* O provisionamento do Control Plane e do Node Pool leva cerca de 7 a 10 minutos. Aguarde até que o cluster fique **Active** e na aba **Node pools** os 2 nós apareçam com status **Active** (`Ready`).

![OKE](docs/images/2.png)

---

### Fase 3: Preparar o Repositório OCIR e o Token de Acesso

Antes de abrir o terminal, crie o repositório de imagens e o token para o `docker login`.

1. No menu (**☰**) $\rightarrow$ **Developer Services** $\rightarrow$ **Containers & Artifacts** $\rightarrow$ **Container Registry**.
2. Clique em **Create repository**:
* **Repository name:** `langgraph-nim`
* **Access:** **Private**
* Clique em **Create**.


3. Anote o **Namespace** exibido no topo da página do Container Registry (ex.: `<TENANCY_NAMESPACE>`).
4. Clique no ícone do seu **Perfil** (canto superior direito do Console) $\rightarrow$ **My profile** $\rightarrow$ **Auth Tokens** (menu esquerdo) $\rightarrow$ **Generate token**.
5. Dê uma descrição (ex.: `token-oke-lab`), clique em **Generate token** e **copie imediatamente** a string gerada.

* *Verificação:* Você tem em mãos o `Namespace` da tenancy, a sigla da região (ex.: `gru` para São Paulo ou `vcp` para Vinhedo) e o `Auth Token`.
![OCR](docs/images/3.png)
---

### Fase 4: Escrever o Código e Buildar a Imagem via CLI (Cloud Shell)

Agora tudo será executado via CLI. Abra o **OCI Cloud Shell** clicando no ícone **`>_`** no canto superior direito do Console do OCI.

#### 1. Criar a estrutura do projeto

```bash
mkdir -p ~/oke-nim-demo && cd ~/oke-nim-demo

```

#### 2. Criar o `requirements.txt`

```bash
cat << 'EOF' > requirements.txt
fastapi==0.115.6
uvicorn==0.34.0
langgraph==0.2.60
langchain-core==0.3.28
langchain-nvidia-ai-endpoints==0.3.7
EOF

```

#### 3. Criar o código do Agente (`app.py`)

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

#### 4. Criar o `Dockerfile`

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

#### 5. Fazer Build e Push para o OCIR

Substitua os valores nas variáveis abaixo pelos dados da sua conta (use `linux/amd64` se criou nós Intel/AMD ou `linux/arm64` se usou Ampere A1):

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

* *Verificação:* O comando `docker push` finaliza exibindo o digest `sha256:...` da tag `v1` publicada no OCIR.

---

### Fase 5: Fazer o Deploy no OKE via `kubectl`

#### 1. Configurar o acesso do `kubectl` ao cluster OKE

No Console do OCI, na página do seu cluster `oke-lab-nim`, clique em **Access Cluster**, copie o comando da aba **Cloud Shell Access** e cole no terminal:

```bash
oci ce cluster create-kubeconfig --cluster-id <CLUSTER_OCID> --file $HOME/.kube/config --region sa-saopaulo-1 --token-version 2.0.0 --kube-endpoint PUBLIC_ENDPOINT

```

* *Verificação:* Rode `kubectl get nodes`. Os 2 nós do OKE devem aparecer como `Ready`.

#### 2. Criar o Namespace e os Secrets

Substitua `nvapi-...` pela sua chave gratuita obtida em [build.nvidia.com](https://build.nvidia.com):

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

* *Verificação:* `kubectl get secrets -n ai-agents` lista `ocir-secret` e `nim-api-secret`.

#### 3. Gerar o manifesto `deploy.yaml` e aplicar no OKE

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

* *Verificação:* Execute `kubectl get pods,svc -n ai-agents -w`. Aguarde os 2 Pods ficarem `1/1 Running` e o campo `EXTERNAL-IP` do Load Balancer ser exibido (pressione `Ctrl+C` para sair do watch).
![NIM](docs/images/4.png)
---

### Fase 6: Roteiro de Teste ao Vivo para Gravar o Vídeo

Com o ambiente no ar, você pode gravar a tela mostrando os três comandos abaixo em sequência para comprovar o funcionamento real:

1. **Mostrar a infraestrutura ativa no OKE:**
```bash
kubectl get nodes
kubectl get pods,svc -n ai-agents

```


2. **Disparar uma requisição que força o *Tool Calling* no grafo:**
```bash
export LB_IP=$(kubectl get svc langgraph-nim-service -n ai-agents -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

curl -s -X POST http://${LB_IP}/invocar \
  -H "Content-Type: application/json" \
  -d '{"pergunta": "Consulte a saúde dos serviços no ambiente de producao e me dê um resumo."}' | python3 -m json.tool

```


3. **Exibir os logs do Pod comprovando a execução no cluster:**
```bash
kubectl logs -l app=langgraph-nim-agent -n ai-agents --tail=20

```



*(Nota para gravação: se a política da sua empresa impedir a criação de Load Balancers com IP público, basta alterar `type: LoadBalancer` para `type: ClusterIP` no `deploy.yaml` e rodar `kubectl port-forward svc/langgraph-nim-service 8080:80 -n ai-agents &` para testar via `http://localhost:8080/invocar`.)*
