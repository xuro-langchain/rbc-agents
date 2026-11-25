# Worked example 4: an LLM judge

Is the rationale short enough for a committee to read in a minute?

In LangSmith: Online Evaluators, new evaluator, LLM-as-a-judge. Map the memo to the `{{memo}}` variable from `output.structured_response`. The judge returns one boolean, `concise_rationale`, and a comment.

## Prompt

    You review credit memos for a bank's credit committee.

    Read the memo below. Look only at its rationale.

    Pass the memo if the rationale is five sentences or fewer and each sentence adds a fact or a reason.
    Fail it if the rationale is longer, or if it repeats the ratios without saying what they mean for the decision.

    Give your verdict and one sentence that says why.

    <memo>
    {{memo}}
    </memo>
