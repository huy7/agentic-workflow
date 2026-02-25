# Add Webhook Directive

When requested to add a new webhook, follow these steps:

1. **Create Directive**: Create a new specific directive file for the webhook in the `directives/` folder (e.g. `directives/my_new_webhook.md`).
2. **Setup Execution**: If new Python execution tools are needed for the webhook, add them under `execution/`.
3. **Register Webhook**: Add a mapping of the new webhook slug to its directive file in `execution/webhooks.json`.
   ```json
   {
     "my-slug": "directives/my_new_webhook.md"
   }
   ```
4. **Deploy Application**: Redeploy the Modal webhook application using the command:
   ```bash
   modal deploy execution/modal_webhook.py
   ```
5. **Test Webhook**: Hit the newly created endpoint via the appropriate `https://nick-90891--claude-orchestrator-directive.modal.run?slug={slug}` URL to ensure it correctly maps to the directive. Available tools for webhooks: `send_email`, `read_sheet`, `update_sheet`. All webhook activity streams to Slack in real-time.
