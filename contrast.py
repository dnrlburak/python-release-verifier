"""Second, counterbalanced prompt for the same 46 advisory requests."""
from string import Template
import judge,runpy
judge.PROMPT=Template("""<|im_start|>system
Check the proposed decision, not just the original claim. 'supported' requires equal versions. 'refuted' requires different versions. Copy record_id exactly to evidence_id. Give the reason in one short sentence. Output JSON only.
Examples:
claimed 3.11 record_version 3.11 decision supported -> consistent true
claimed 3.12 record_version 3.11 decision supported -> consistent false
claimed 3.10 record_version 3.11 decision refuted -> consistent true
claimed 3.11 record_version 3.11 decision refuted -> consistent false<|im_end|>
<|im_start|>user
$data<|im_end|>
<|im_start|>assistant
""")
runpy.run_module("expanded_judge",run_name="__main__")
