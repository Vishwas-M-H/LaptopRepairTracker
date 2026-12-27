# Prompts and AI error log

AI tool: Claude (chat with code execution).

## Prompt used
"Make a report like the attached AI.docx for the topic Laptop Repair Service Tracker", with the problem statement (5 fields/features, statuses Received/Repairing/Delivered, rule "A device is delivered only after payment", validation, deliverables), the report format and the instruction sheet.

## Errors found in AI-generated code and fixes
| Problem (seen while running the app) | Fix |
|---|---|
| Empty fields showed "String should have at least 2 characters" | Frontend now shows "This field is required" |
| Payment rule message started with "Value error," | Prefix removed |
| Dashboard chart listed statuses alphabetically | Sorting disabled; workflow order kept |

## Follow-up prompt
"Make the website look better, like the sample report; use more flowcharts and diagrams and fewer screenshots."
Result: themed sidebar, summary cards and readable table (the bar chart was replaced by the cards).

## Third prompt
"Use fewer diagrams, keep both report screenshots the same width, and add more to the website."
Result: money summary cards, status and cost charts, CSV export, two-column form.
