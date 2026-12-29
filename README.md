# Weather Dashboard

![Rain forecast](https://nishad2m8.github.io/weather-dashboard/frames/rain_0.jpg)

Turns the [Windy](https://www.windy.com/) rain forecast into 8 JPG frames (24 hours, 3-hour steps, 800×480) that an ESP32 display can loop as an animation.

Every 3 hours a GitHub Action opens `windy.html`, steps the forecast time, takes the screenshots and publishes them to GitHub Pages. The images are not committed.

**Frames:** `https://nishad2m8.github.io/weather-dashboard/frames/rain_0.jpg` to `rain_7.jpg`
**Times (UTC):** https://nishad2m8.github.io/weather-dashboard/frames/frames.json

## Run it yourself

```bash
pip install -r requirements.txt
playwright install chromium
python render_windy.py
```

To change the map, edit the iframe `src` in `windy.html` (`lat`, `lon`, `zoom`, `overlay`). Keep the size at 800×480 to match the display.
