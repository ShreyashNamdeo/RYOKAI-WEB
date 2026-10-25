# Ryokai Web

Ryokai is an AI esports decision-analysis platform.

## Setup

1. Copy `.env.example` to `.env`
2. Run `./run.ps1` (Windows) or `./run.sh` (Linux/Mac)
3. The app will be available at http://localhost:8000

## Switching to live mode
Set `RIOT_MODE=live` in your `.env` file. (Note: currently a stub, requires implementation).

## Endpoints
| Endpoint | Method | Description |
| --- | --- | --- |
| `/api/auth/dev-login` | POST | Login for dev mode |
| `/api/auth/me` | GET | Get current user |
| `/api/auth/logout` | POST | Logout |
| `/api/stats/overview` | GET | Get stats overview |
| `/api/matches` | GET | List matches |
| `/api/analysis/{match_id}` | POST | Trigger analysis |
| `/api/analysis/job/{job_id}/stream` | GET | Stream analysis progress |
| `/api/card/{riot_id}.svg` | GET | Get mind card SVG |
| `/api/events` | POST | Track events |
| `/api/ads/slots` | GET | Get ads slots |
| `/api/ads/impression` | POST | Track ad impression |
| `/api/ads/click` | POST | Track ad click |
| `/api/admin/traction` | GET | Get admin traction stats |

## Demo Script
1. Go to http://localhost:8000
2. Login with `Lucifero#IND1` and region `AP`
3. Go to Dashboard and click "Analyse" on a match
4. Watch the live analysis stream!
