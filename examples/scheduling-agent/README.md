# Example: scheduling agent

<!-- CARRIED OVER from the draft fixture. The sample feature, its fixed version and a finished eval set are built in week 2. -->

Books and cancels meetings for a user. It reads a calendar, calls tools (search availability, create event, cancel event, send invite) over several steps, and confirms the outcome. Users: office staff. Inputs: natural-language requests. Outputs: calendar changes and a confirmation message.

Planted bugs: `planted-bugs.csv`. A good eval set catches every one and does not flag the fixed version.
