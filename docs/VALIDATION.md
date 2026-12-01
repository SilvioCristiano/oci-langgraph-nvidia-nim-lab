# Validation and scope

The dependency versions retain the supplied recipe's baseline. They are not a current security certification or a production lockfile; transitive dependencies are not fully pinned. Review advisories and refresh dependencies before production use.

Local validation covers imports, the health route, input validation, a mocked model-to-tool-to-model graph cycle, recursion bounds, manifest structure, and the publication scan. Mocked responses do not establish actual NVIDIA model compatibility.

No OCI infrastructure is provisioned by repository publication. A real OCIR push, OKE rollout, NVIDIA inference request, public Load Balancer, and private GPU NIM require the operator's environment and are not claimed as validated here.

The graph's `tools` node is deliberately named to match LangGraph's default `tools_condition` routing. The tool returns simulated status only. Application logs omit prompts, final answers, credentials, and raw provider exception details.
