# SmartDesk AI

SmartDesk AI is a Python service desk application that matches IT requests to troubleshooting articles, assigns priorities, and routes tickets to support teams. Employees can confirm when a recommendation works. Support staff can review escalations and track how tickets were resolved.

[Open SmartDesk AI on Render](https://smartdesk-ai-g7m5.onrender.com/)

The hosted app uses synthetic tickets. Select **Use IBM watsonx.ai for eligible requests** to have IBM draft guidance from your request and the matching article. Use fictional examples only. Refreshing the page resets your tickets. Run the application locally to save tickets across sessions.

## Run locally

Use Python 3.10 or later. The local server uses only the standard library.

1. Open a terminal in the project directory.
2. Run `python3 app.py` on macOS or Linux, or `py app.py` on Windows.
3. Open [localhost on port 8000](http://127.0.0.1:8000).
4. Press Ctrl+C in the terminal to stop the server.

On first launch, SmartDesk creates `data/smartdesk.db` with 120 synthetic tickets. Changes persist across restarts. To start over, stop the server and move the database file to a backup location before restarting.

## Ticket routing

The Python API ranks articles in `knowledge.json` by keyword overlap. A matching article supplies the category, support team, and troubleshooting steps. For example, a VPN connection problem can return steps that the employee can use to resolve the ticket. A suspicious email goes directly to specialist review.

The support queue tracks ticket status and distinguishes self-service from agent-assisted resolutions. Analytics shows ticket volumes and resolution outcomes. The capacity calculator estimates hours from adjustable assumptions. Those estimates do not measure actual time saved.

## Optional IBM watsonx.ai setup

Copy `.env.example` to `.env` beside `app.py`. Replace each placeholder with the corresponding value from your IBM account.

| Variable | Value |
| --- | --- |
| `WATSONX_API_KEY` | IBM Cloud API key |
| `WATSONX_URL` | Regional service URL |
| `WATSONX_PROJECT_ID` | Project ID |
| `WATSONX_MODEL_ID` | Model ID available in your region |

Keep `.env` private. Existing shell variables take precedence. Restart the server and select **Use IBM watsonx.ai** in the request form. See the [IBM API reference](https://cloud.ibm.com/docs/apis/watsonx-ai) for service details.

For eligible requests, the server sends the request text and matched article to IBM to draft guidance. API usage may incur charges. Classification and priority stay local. High-priority requests and requests without a matching article skip generation. If the IBM call fails, the application shows the local guidance and identifies the fallback.

## Tests and evaluation

- Run `python3 -m unittest discover -s tests -v` to check routing, ticket storage, and hosted request handling.
- Run `python3 evaluate.py` to evaluate classification on 20 manually labeled synthetic requests. Results describe this small set only.

## Rebuild the browser version

Run `python3 build_demo.py` to regenerate `docs/index.html` for GitHub Pages. The build creates a temporary database with synthetic records and leaves your local tickets untouched.

## Limitations

This proof of concept uses fictional articles and has no authentication, role-based permissions, or external ticketing integration. Anyone with access to the local application can change ticket statuses. Use synthetic requests and keep the local server bound to localhost.
