<div align="center">
  <h1>main-sites</h1>
  <p><strong>A list of your local services in, one home page with live status out.</strong><br>You list the services; the server checks them and takes the pictures.</p>
  <p>
    <img src="https://img.shields.io/badge/platform-macOS-lightgrey?style=flat" alt="Platform: macOS">
    <img src="https://img.shields.io/badge/Python-3.9-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.9">
    <img src="https://img.shields.io/badge/license-MIT-blue?style=flat" alt="License: MIT">
    <img src="https://img.shields.io/badge/dependencies-none-lightgrey?style=flat" alt="No Python dependencies">
  </p>
  <p><b>English</b> · <a href="README.ko.md">한국어</a></p>
  <p>
    <a href="#features">Features</a> ·
    <a href="#screenshots">Screenshots</a> ·
    <a href="#quick-start">Quick start</a> ·
    <a href="#usage">Usage</a> ·
    <a href="#how-it-works">How it works</a> ·
    <a href="docs/reference.md">Reference</a>
  </p>
</div>

main-sites shows every web service on your Mac as an icon on one page, like a phone's home screen. It opens each address every minute, so a stopped server or a bad certificate shows up before you click. Each icon is a recent screenshot of the service itself.

<p align="center">
  <img src="docs/screenshots/main.webp" width="100%" alt="Home page with nine service icons, one of them marked as down, and a list of favorites">
</p>

> [!NOTE]
> This is a personal project for one Mac. The page is in Korean and has no login.

## Features

- **Icon grid**: every service on one page, with a layout that fits phones.
- **Live status**: a real request to each address every 60 seconds, with certificates checked.
- **Automatic icons**: a new screenshot of each running service every 30 minutes.
- **Details on demand**: descriptions, response times and errors in a folded list.
- **Shared favorites**: save web pages or file paths once and see them on every device.
- **No packages to install**: one Python file that uses only the standard library.

## Screenshots

**Open the page on a phone, and unfold the list to see each service's status**

<img src="docs/screenshots/phones.webp" width="100%" alt="Two phone-width views: icons with favorites, and the unfolded list of descriptions and response times">

## Quick start

### Requirements

- macOS (its `sips` tool resizes the screenshots)
- Python 3, tested with the 3.9.6 that comes with Apple's command line tools
- [Google Chrome](https://www.google.com/chrome/) for the icons; without it the page shows the first letter of each name

### Install

```bash
git clone https://github.com/huklee/main-sites.git
cd main-sites

# Your own list, ignored by Git
cp services.example.json services.json
```

Then replace the entries in `services.json` with your own services.

### Run

```bash
/usr/bin/python3 server.py   # open http://127.0.0.1:58400/
```

Only this Mac can reach that address. To open the page from other devices, put a reverse proxy in front of it. There is no login, so keep it on a private network.

## Usage

1. **Add a service.** Add an entry to `services.json`. The list needs no restart; the status follows within a minute and the icon on the next round.

   ```json
   {
     "id": "notes",
     "name": "Notes",
     "category": "Documents",
     "description": "Quick notes and lists",
     "url": "http://127.0.0.1:3000/"
   }
   ```

2. **Check now.** Press **다시 확인** (check again) to refresh the status and the icons.
3. **See the details.** Open **서비스 설명과 상태** (descriptions and status).
4. **Save a favorite.** Press **+ 추가** (add) to type an address, or **📋 클립보드** (clipboard) to use the one you copied. Clicking a saved file path copies it.

The name at the top of the page is `title` in `services.json`.

## How it works

| Step | What happens | Where |
|---|---|---|
| List | Reads the services on every request | `services.json` |
| Check | Requests each address; any answer below 500 counts as up | `check()` in `server.py` |
| Icon | Takes a screenshot with headless Chrome and resizes it | `screenshot()` in `server.py` |
| Page | Draws the icons, status and favorites | `static/index.html` |

### Your data

Your list is in `services.json`; favorites, screenshots and the log are in `data/`. Git ignores both. Back up `services.json` and `data/favorites.json`; the rest is made again. The server contacts only the addresses you list or save. A saved page's preview image loads in your browser from that page's site.

## Documentation

- [Reference](docs/reference.md): service fields, settings, checks, stored files and HTTP addresses

## Development

### Project structure

```
bin/      Start script that writes the log to data/
docs/     Reference and screenshots
static/   The page
tests/    Tests with small local servers
```

### Tests

```bash
/usr/bin/python3 -m unittest tests/test_server.py
```

## Credits

- The services, names and files in the screenshots are made up. The Python logo is a trademark of the [Python Software Foundation](https://www.python.org/psf/trademarks/) and appears as a saved page's preview.

## License

[MIT](LICENSE)
