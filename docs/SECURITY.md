# Data handling and publication

All account-specific values in this repository are placeholders or collected interactively. No real OCI resource IDs, tenancy namespaces, login usernames, passwords, tokens, kubeconfigs, or public endpoints are required in Git. The illustration contains architecture labels only.

- Enter credentials only at hidden prompts. Do not paste them into commands, source code, screenshots, issues, or commit messages.
- Keep rendered deployment files under `.local/`, which Git and the Docker build exclude. Do not override ignore rules.
- Registry login configuration and kubeconfig remain on the workstation or Cloud Shell, outside this repository. Do not record their contents.
- Kubernetes Secrets are not inherently an external vault. Base64 encoding is not encryption. Restrict RBAC and evaluate OCI Vault integration, encryption, and rotation for production.
- The external model receives prompts and tool outputs. Local execution does not automatically prevent disclosure of internal data. Use synthetic data for this lab and review all outbound fields before connecting real systems.
- The application has no client authentication, TLS termination, or rate limiting. Prefer the default port-forward path. If demonstrating the optional public Load Balancer, restrict network access and use synthetic questions. Add authentication, authorization, TLS, request quotas, and audited tools before a real deployment.
- `/health` checks process availability, not NVIDIA reachability or model quality. Each request starts a new graph; there is no durable conversation state.
- Avoid recording raw node, service, or account listings: they can reveal IP addresses and resource names. Mask them in videos.

Run `python3 scripts/check-publication.py` before each push and review the staged diff. Pattern scanning reduces accidental exposure but cannot prove that every sensitive value has been removed. If a real secret ever reaches Git, revoke it and remove it from history; deleting it in a later commit is insufficient.
