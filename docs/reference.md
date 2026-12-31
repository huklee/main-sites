# Reference

## Services

`services.json` holds `{"title": "...", "services": [...]}`; `title` is the name at the top of the page. It is read on every request. Without this file the server uses `services.example.json`.

| Field | Meaning |
|---|---|
| `id` | Unique name; also the screenshot's file name |
| `name`, `category`, `description` | Shown on the page; each category has its own color |
| `url` | Opened on click and used for the status check |
| `preview_url` | Optional: another address for the screenshot, such as a login page |
| `local_only` | Optional: `true` if only this Mac can open it; the icon is then not a link |
| `note` | Optional: the tooltip of an icon that is not a link, when there is no error |

## Settings

Environment variables of `server.py`:

| Variable | Default | Meaning |
|---|---|---|
| `LISTEN` | `127.0.0.1:58400` | Address and port |
| `MAIN_SITES_DATA` | `data/` | Folder for favorites and screenshots |
| `CHROME` | `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` | Browser for the screenshots |
| `CHECK_EVERY` | `60` | Seconds between status checks |
| `PREVIEW_EVERY` | `1800` | Seconds between screenshot rounds |

## Status checks

- A real request to `url`, with the certificate verified. Certificate and connection errors are shown on the page.
- A redirect (for example to a login page) counts as up. So does any other answer below 500, including 404.

## Screenshots

- Headless Chrome with a new, empty profile, so a service that needs a login shows its login page.
- 1280×800, resized to 640 px wide with `sips`. A nearly blank capture is retried with longer waits.
- A service that is down keeps its last screenshot.

## Stored files

| File | Content |
|---|---|
| `data/favorites.json` | Favorites, with the title, description and image address of each page |
| `data/previews/ID.jpg` | Screenshots |
| `data/serve.log` | Output, when started with `bin/main-sites-serve` |

## HTTP addresses

| Request | Result |
|---|---|
| `GET /api/services` | Services, status, screenshot times |
| `GET /preview/ID` | A screenshot |
| `GET /api/favorites` | Favorites |
| `POST /api/favorites` | Replaces the whole list (up to 500) |
| `POST /api/refresh` | Starts a check and a screenshot round |

Both `POST` requests need the header `X-Main-Sites: 1`, which other websites cannot send.
