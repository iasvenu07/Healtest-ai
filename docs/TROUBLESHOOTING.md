# Troubleshooting

| Symptom | Check | Solution |
| --- | --- | --- |
| Pages shows sample data | Look for the Interactive preview banner | Use the full application setup for execution and accounts |
| Pages is missing or assets fail | Check the Pages workflow and repository Pages source | Check that the source is gh-pages at / (root) and the base path is /Healtest-ai. See [deployment](DEPLOYMENT.md) for the alternate Actions setup |
| Dashboard cannot reach API | Open the local API docs and inspect process output | Start both services with `./start.sh`; API defaults to port 8100 |
| Browser executable missing | Inspect `CHROMIUM` and installed Chromium path | Install Chromium or set the executable path before startup |
| Host rejected | Compare URL host with `STAGING_HOSTS` | Allow the exact HTTPS staging host and required asset hosts |
| Custom generation unavailable | Check server configuration without printing secrets | Set `OPENAI_API_KEY` and `STAGING_HOSTS`, restart and inspect provider billing/access |
| Sign-in returns 401 | Confirm credentials and session age | Sign in again; sessions expire after eight hours |
| Registration returns 403 | Check whether an invitation is configured | Enter the operator-provided invitation code |
| Another account's run returns 404 | Compare signed-in account with run owner | Sign in as the owner; cross-account access is intentionally denied |
| No confident match | Inspect original fingerprint and candidate ambiguity | Fix the locator or scenario and establish a new baseline |
| Multi-page run stops | Inspect stage number, page URL and last action | Write one stage per line and finish each nonfinal stage with navigation |
| Failed generation has no complete script | Inspect its failure screenshot and logs | Correct the scenario and use Run again to regenerate |
| Run allowance reached | Open Settings and check UTC monthly attempts | Use the configured subscription flow or wait for the next month |
| Billing is disabled | Check all Stripe variables and APP_URL | Configure test-mode keys, recurring price, portal and webhook |
| Plan stays Free after checkout | Choose **Settings → Refresh plan** and check the subscription status and price in Stripe | Verify the price ID, webhook endpoint and signing secret. Retry any missed event |
| Redis is unavailable | Inspect Redis connection and logs | Restore Redis; matching continues without its cache |
| Docker reports no space | Inspect disk usage on the deployment host | Increase storage, then rebuild; never remove database volumes to make space |
| Java workbook logs a missing provider | Inspect application logging configuration | Supply a compatible Log4j implementation in the consuming application |

For a bug report, include reproduction steps, expected and actual behavior, versions, and sanitized logs. Remove API keys, cookies, passwords and customer screenshots before sharing. The issue template provides these fields.
