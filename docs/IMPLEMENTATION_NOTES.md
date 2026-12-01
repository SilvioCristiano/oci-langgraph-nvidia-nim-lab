# Maintained implementation companion: repository source files

## 1. Prerequisites and scope

You need an OCI compartment with permissions for networking, OKE, compute, OCIR, and Load Balancers; enough CPU/service quota; and a NVIDIA API Catalog account with an API key and an available model that supports tool calling. Use an approved sandbox compartment and synthetic data.

This lab does not require an OCI GPU. It can still incur infrastructure and inference charges. Check current quotas, pricing, and organizational policies first. If an approved OKE cluster already exists, reuse it and begin at step 4 after checking its networking.

Use Cloud Shell for OCI CLI and kubectl, and a Linux container build environment with Podman or Docker. Cloud Shell uses Podman on Oracle Linux 8; do not assume a Docker Engine is installed. Check the [Cloud Shell documentation](https://docs.oracle.com/en-us/iaas/Content/API/Concepts/cloudshellintro.htm) and your session's tools with `command -v podman`, `command -v docker`, `command -v oci`, and `command -v kubectl`. Cloud Shell public-network access depends on tenancy policy; use an approved network with NVIDIA egress.

Commands below use Bash. Switch to `bash` if necessary. Do not enable shell tracing (`set -x`). Keep your terminal and screen recordings free of account identifiers.

## 2. Create the VCN and egress path

1. In OCI Console, select the approved compartment, then open **Networking → Virtual Cloud Networks → Start VCN Wizard**.
2. Select **Create VCN with Internet Connectivity**. Use a generic lab name such as `vcn-oke-nim`.
3. Select non-overlapping private CIDRs approved for your environment. Example ranges `10.0.0.0/16`, `10.0.0.0/24`, and `10.0.1.0/24` are illustrative private networks, not account identifiers.
4. Review and create the network. Verify the Internet Gateway, NAT Gateway, Service Gateway, route tables, and subnets actually created by the wizard.
5. Configure private worker/pod egress to the NAT Gateway for outbound HTTPS to the NVIDIA endpoint `integrate.api.nvidia.com`, with working DNS. Configure OCI service access as required for OCIR image pulls.
6. Plan the OKE API endpoint subnet and any separate VCN-native pod subnet. A generic VCN wizard does not by itself guarantee every OKE subnet, route, NSG, or security rule is ready.

Keep the API endpoint, worker, pod, service, and Load Balancer CIDRs and rules consistent with [Oracle's OKE networking requirements](https://docs.oracle.com/en-us/iaas/Content/ContEng/Concepts/contengnetworkconfig.htm). Do not open all ingress as a shortcut.

## 3. Provision a CPU-only OKE cluster

1. Open **Kubernetes Clusters (OKE) → Create cluster**.
2. To reuse the VCN from step 2, use **Custom create** and explicitly choose the existing network resources. Alternatively, use **Quick create** and let OKE create a new network; in that case, skip the separate VCN workflow rather than leaving an unused VCN.
3. Use a generic name such as `oke-lab-nim` and a currently supported Kubernetes version. Choose managed CPU workers in private subnets.
4. Choose an available, approved CPU shape. Two nodes with 2 OCPUs and 16 GB RAM each are an illustrative configuration, not a requirement or an Always Free guarantee. Match the image architecture to AMD/Intel (`amd64`) or Ampere (`arm64`).
5. For a public Kubernetes API endpoint, restrict access according to policy and allow the approved client path. A private endpoint requires Cloud Shell private networking or another client with private reachability.
6. Review the resource estimate, create the cluster, and wait for the cluster to become **Active** and workers to become **Ready**. Timing depends on capacity and configuration.

## 4. Create a private OCIR repository and credentials

1. Open **Container Registry** and create a private image repository named `langgraph-nim` in the approved compartment.
2. Obtain the registry hostname for your region and your tenancy's Object Storage namespace from Console. Do not commit them.
3. In your user profile, generate an **Auth Token** for OCIR. Store it in an approved secret manager.
4. Obtain your correct OCIR login username format from your tenancy's identity configuration. Identity-domain/federated and local-user formats can differ. Do not replace the token with your console password.
5. Generate a NVIDIA API key through [NVIDIA's API Catalog](https://build.nvidia.com). Select an available tool-capable model and record its model ID locally. This guide intentionally avoids relying on a model remaining available forever.

## 5. Get the source and configure kubectl

```bash
git clone https://github.com/SilvioCristiano/oci-langgraph-nvidia-nim-lab.git
cd oci-langgraph-nvidia-nim-lab
```

On the cluster's **Access Cluster** page, select the instructions matching your network path. Run the generated kubeconfig command locally; do not paste its OCID into the repository. To avoid storing identifiers in shell history, this equivalent pattern prompts for them without echoing:

```bash
read -r -s -p 'Cluster OCID (hidden): ' CLUSTER_OCID; printf '\n'
read -r -s -p 'OCI region identifier (hidden): ' OCI_REGION; printf '\n'
# Use PRIVATE_ENDPOINT instead if your cluster access instructions require it.
oci ce cluster create-kubeconfig \
  --cluster-id "$CLUSTER_OCID" \
  --file "$HOME/.kube/config" \
  --region "$OCI_REGION" \
  --token-version 2.0.0 \
  --kube-endpoint PUBLIC_ENDPOINT
unset CLUSTER_OCID OCI_REGION
kubectl get nodes
```

Check node readiness locally. The listing can reveal resource names and IPs; do not publish raw output. The kubeconfig is outside this repository and contains account-specific configuration.

## 6. Build and push the container

Run this step on your supported container build host. If you build elsewhere, push the image there and set `IMAGE_URI` again in the deployment terminal using a hidden prompt.

```bash
# Choose the engine installed on your build host.
export CONTAINER_ENGINE=podman
# For an approved Docker environment: export CONTAINER_ENGINE=docker

read -r -s -p 'OCIR registry hostname (hidden): ' OCIR_REGISTRY; printf '\n'
read -r -s -p 'Tenancy namespace (hidden): ' TENANCY_NAMESPACE; printf '\n'
read -r -s -p 'Full OCIR login username, including namespace (hidden): ' OCIR_USERNAME; printf '\n'
read -r -s -p 'OCI auth token (hidden): ' OCIR_AUTH_TOKEN; printf '\n'
export IMAGE_URI="${OCIR_REGISTRY}/${TENANCY_NAMESPACE}/langgraph-nim:v1"

printf '%s' "$OCIR_AUTH_TOKEN" | "$CONTAINER_ENGINE" login \
  "$OCIR_REGISTRY" --username "$OCIR_USERNAME" --password-stdin
unset OCIR_AUTH_TOKEN OCIR_USERNAME

# Use linux/arm64 for Ampere nodes. Cross-platform builds may need emulation;
# a native build host matching the worker architecture is the simplest option.
"$CONTAINER_ENGINE" build --platform linux/amd64 -t "$IMAGE_URI" .
"$CONTAINER_ENGINE" push "$IMAGE_URI"
"$CONTAINER_ENGINE" logout "$OCIR_REGISTRY"
unset OCIR_REGISTRY TENANCY_NAMESPACE
```

Confirm the push succeeds and the image appears in the private repository. Registry login arguments and push output can contain account metadata; keep them out of recordings. No credentials are included in the image build context.

## 7. Create namespace and secrets

```bash
kubectl create namespace ai-agents
python3 scripts/create-secrets.py
```

If the namespace already exists, reuse it. The helper asks for the registry, full OCIR username, OCI auth token, and NVIDIA key using hidden prompts. It sends Secret objects to kubectl over standard input without writing secret manifests or putting secret values in command arguments. It also asks for your chosen model ID.

It creates `ocir-secret` and `nim-api-secret`. Secret values remain in Kubernetes and should be protected with RBAC and appropriate encryption. The helper fails if a named Secret already exists; inspect or rotate it using your approved process rather than printing its contents.

To confirm names only:

```bash
kubectl get secrets -n ai-agents -o custom-columns=NAME:.metadata.name
```

## 8. Render and deploy

If `IMAGE_URI` is not set in this shell, enter it without storing the value in command history:

```bash
if [ -z "${IMAGE_URI:-}" ]; then
  read -r -s -p 'Full OCIR image URI (hidden): ' IMAGE_URI; printf '\n'
  export IMAGE_URI
fi
python3 scripts/render-deploy.py
kubectl apply -f .local/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl rollout status deployment/langgraph-nim-agent -n ai-agents --timeout=300s
```

The rendered manifest contains your private registry path and stays in ignored `.local/`. Do not commit it. The application exposes `/health` and `/invoke`; the public API uses English field names `question` and `answer`.

Check the deployment locally:

```bash
kubectl get pods -n ai-agents
```

Two ready replicas show that the application can start. Health checks do not call NVIDIA; only the next step validates live inference.

## 9. Test through port forwarding

In one terminal connected to the cluster:

```bash
kubectl port-forward -n ai-agents svc/langgraph-nim-service 8080:80
```

In a second terminal on the same host:

```bash
curl --fail-with-body -sS http://127.0.0.1:8080/health
curl --fail-with-body -sS http://127.0.0.1:8080/invoke \
  -H 'Content-Type: application/json' \
  -d '{"question":"Use the service health tool to check production and summarize the result."}' \
  | python3 -m json.tool
```

In Cloud Shell, use two sessions reaching the same forwarding host, or run port forwarding in the background in your current shell and stop that job afterward.

Expected shape (wording varies):

```json
{
  "answer": "The simulated production check reports an active cluster, a healthy load balancer, and an online database.",
  "simulated_tool_data": true
}
```

The flag describes the application's data source; it does not prove the model called the tool. Confirm the tool invocation in application logs:

```bash
kubectl logs -n ai-agents -l app=langgraph-nim-agent --tail=30
```

Look for `Synthetic service-health tool executed`. A natural-language request encourages tool use but does not force the model to call it. If no tool event appears, check model tool support and its returned behavior. The code bounds the graph to eight steps to avoid an unbounded tool loop.

For a video, show the architecture image, a sanitized readiness summary, this synthetic request/response, and the tool log. Hide usernames, OCIDs, registry paths, public endpoints, and terminal chrome that identifies your account.

## 10. Optional: demonstrate the OCI Load Balancer path

The diagram's public entry point is optional and billable. Follow organizational access policies. This API has no built-in authentication or TLS; restrict ingress to the approved demo client and use synthetic data. For unrestricted or production use, add authentication, authorization, TLS, and rate limiting first.

Review the cluster's default Load Balancer subnet. If necessary, copy `k8s/loadbalancer.yaml` to `.local/loadbalancer.yaml` and add the `service.beta.kubernetes.io/oci-load-balancer-subnet1` annotation there with the correct subnet identifier; keep that file untracked. Configure subnet routing, NSGs, and backend connectivity according to Oracle's documentation. Do not assume that a public API endpoint implies a valid public Load Balancer subnet.

```bash
# If you customized the ignored manifest, apply that local file instead.
kubectl apply -f k8s/loadbalancer.yaml
kubectl get svc langgraph-nim-service -n ai-agents
```

Wait for the external address. Use the approved endpoint locally in Postman, sending `POST /invoke`, `Content-Type: application/json`, and the same synthetic JSON body from step 9. Avoid placing the actual endpoint into tracked files or screenshots. Remove the optional Load Balancer when finished; wait for OCI deletion before considering the resource cleaned up.

## 11. Troubleshooting

| Symptom | What to check |
| --- | --- |
| Cannot reach Kubernetes API | Endpoint type, kubeconfig region, IAM permissions, client network, and NSGs. |
| ImagePullBackOff | Private repository path, image tag, node architecture, OCIR Secret format, and registry reachability. |
| Exec format error | Container architecture differs from the node; build for the correct architecture. |
| Inference returns 502 | NVIDIA key/quota, selected model availability and tool support, DNS, NAT route, HTTPS egress. Raw provider errors are deliberately omitted from public responses and logs. |
| Agent iteration limit | Model keeps requesting tools; inspect behavior with synthetic data and use a compatible model. |
| Pods healthy but inference fails | `/health` is a process probe and does not validate the model endpoint. |
| Load Balancer stays pending | IAM policies, service limits, chosen subnets, routes, and supported annotations. |

## 12. Optional evolution to private NIM

A private GPU-backed NIM deployment requires separate GPU capacity, licensing/access review, model deployment, networking, and operational validation. Once it is available, configure `NVIDIA_BASE_URL` and the matching `NVIDIA_MODEL` through your deployment's configuration process. Supply appropriate authentication for that endpoint. Re-test tool calling, model behavior, latency, resource capacity, and data handling.

The configurable client reduces application changes; it does not guarantee model equivalence, zero migration effort, regulatory compliance, or production readiness.

## 13. Cleanup

Stop port forwarding. Remove only resources created for this lab:

```bash
kubectl delete service langgraph-nim-service -n ai-agents
kubectl delete deployment langgraph-nim-agent -n ai-agents
kubectl delete secret ocir-secret nim-api-secret -n ai-agents
```

If the namespace was dedicated to the lab, remove it after verifying no other workloads use it. Confirm any OCI Load Balancer is deleted. Delete dedicated lab node pools/clusters, image versions, and network resources through Console when no longer needed. Do not delete an existing shared cluster or VCN. Revoke temporary NVIDIA keys and OCI auth tokens, and remove local registry sessions. Check OCI for remaining billable resources.
