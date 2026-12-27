from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    study: Literal['cale59-published-replay-v3']
    source_rev: str = Field(pattern=r'^[0-9a-f]{40}$')
    hf_rev: str = Field(pattern=r'^[0-9a-f]{40}$')
    reference_device: Literal['Apple M3 Pro 18 GiB']
    python: Literal['3.12.13']
    tool_boundary: Literal['workspace sandbox at dispatch AND at every live grader; X2 entrypoint tested']
    repetitions: Literal[2]
    parts: list[Literal['short', 'v12', 'x6']] = Field(min_length=3, max_length=3)
    micro_batch: Literal[6]
    sampling: Literal['greedy, effort low, no MTP (smoke uses release CLI defaults)']
    max_turns: Literal[12]
    max_step_tokens: Literal[2048]
    max_ctx_tokens: Literal[8192]
    performance_reference: Literal['M5 Max context only']
    comparison: Literal['v3 versus observed v1 short and v2 arena; per-case grades and token/stop comparisons; no historical parity implied']
    review: tuple[Literal['provenance'], Literal['independent scoring']]
