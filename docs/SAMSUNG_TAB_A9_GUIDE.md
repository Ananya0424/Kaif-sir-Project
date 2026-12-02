# Samsung Galaxy Tab A9 Installation & Testing Guide

Target Hardware: **2 × Samsung Galaxy Tab A9 (8.7-inch display, 800×1340 portrait / 1340×800 landscape)**

## Important Browser Requirement for Microphone Access
Android Chrome and Samsung Internet require **HTTPS** (or `localhost`) for Web Speech API / Microphone (`getUserMedia`) permissions.
- For **home Wi-Fi testing**, either deploy behind an HTTPS host (Render / Railway / Cloudflare Tunnel / Caddy TLS) or configure a local HTTPS reverse proxy (e.g., Caddy or Tailscale HTTPS) pointing to port `8000`.
- Plain `http://192.168.x.x:8000` works for all touch UI, quizzes, stories, and text input, while Chrome blocks microphone capture on non-HTTPS LAN IPs unless HTTPS is enabled.

## Installing Kids AI Buddy as a Standalone PWA on Both Tablets

### Tablet 1 — Little Explorer (Age 5, Blue Robot)
1. Open **Google Chrome** on Tablet 1 and navigate to your HTTPS Kids AI Buddy URL.
2. Tap the **⋮ (Menu)** button in the top-right corner -> tap **Install app** (or **Add to Home screen**).
3. Launch **Kids AI Buddy** from the home screen icon (opens full-screen without browser address bar).
4. Tap **AK (Little Explorer • Age 5 • Blue Robot)** to bind Tablet 1's independent child session (`device_id` is generated uniquely per tablet).
5. When prompted, tap **Allow** for Microphone access (push-to-talk only).
6. On the Home Screen, tap **Save Offline Stories** once so stories, quizzes, and Brain Games work without Wi-Fi.

### Tablet 2 — Super Explorer (Age 7, Orange Robot)
1. Repeat steps 1–3 on Tablet 2.
2. Tap **ZAK (Super Explorer • Age 7 • Orange Robot)** to bind Tablet 2's independent child session.
3. Both tablets can now operate **simultaneously** with completely isolated tokens, learning histories, and age-appropriate difficulty levels.

### Parent Monitoring Device
- Open the same URL on the parent's phone or laptop, tap **Parent Command Centre**, and sign in with the parent email & password.

## Physical Device Verification Checklist (To Perform on Hardware)
> **Transparency Note:** Automated backend/frontend tests and responsive builds were verified in our development environment. Physical Samsung Galaxy Tab A9 hardware checks below must be performed directly on the two tablets:

- [ ] Microphone permission prompt & push-to-talk clarity in quiet and noisy rooms
- [ ] Indian English (`en-IN`), Hindi (`hi-IN`), and selected regional language voice pronunciation quality on tablet speakers
- [ ] Tapping **Stop** or **Push to Talk** cleanly interrupts AI speech playback
- [ ] Portrait (800×1340) and Landscape (1340×800) layout ergonomics for a 5-year-old's fingers
- [ ] PWA home screen installation & standalone launch
- [ ] Turning Wi-Fi off shows Offline Mode banner, opens Story Time & Brain Games, and syncs stars upon reconnecting
- [ ] Simultaneous use of Tablet 1 and Tablet 2 updates both children independently on Parent Command Centre
