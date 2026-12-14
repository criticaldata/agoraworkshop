# Infrastructure provenance

Stage I observed eight NVIDIA H100 80 GB GPUs at discovery. This is not historical utilization. Three historical configuration records preserve engine and deployment metadata; they document local Gemma and Qwen configurations and a historical Llama candidate, not admission or effective per-call bindings in the retained pilot. September provider rows establish a separate request/response identity for Qwen3-32B via vLLM. They do not prove a GPU allocation or a deployment's use in November.

Gemini is a communicated external API model; never label its remote inference as NVIDIA-local. Full engine digests, long-context probes, load logs, deployment bindings and service history remain subject to custodian corroboration. No internal addressing, hostname, credential or deployment configuration payload is distributed.
