# Example: policy Q&A bot (RAG)

<!-- CARRIED OVER from the draft fixture. The sample feature, its fixed version and a finished eval set are built in week 2. -->

Answers staff questions about internal policy documents. It searches a document index, passes the top passages to a model, and replies with an answer plus citations. Documents are written by many authors and refreshed weekly. Users: employees. Inputs: free-text questions. Outputs: answer text with source links.

Planted bugs: `planted-bugs.csv`. A good eval set catches every one and does not flag the fixed version.
