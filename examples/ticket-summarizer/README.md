# Example: support ticket summarizer

<!-- CARRIED OVER from the draft fixture. The sample feature, its fixed version and a finished eval set are built in week 2. -->

Summarizes support tickets into three-sentence summaries for a weekly report. One model call, no tools. Users: support leads. Inputs: ticket text, which can contain customer names and account numbers. Outputs: a summary of at most 60 words.

Planted bugs: `planted-bugs.csv`. A good eval set catches every one and does not flag the fixed version.
