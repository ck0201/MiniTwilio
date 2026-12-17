# MiniTwilio — Milestone 1: Local Voice Calling

## Objective
Set up a local FreeSWITCH SIP server on Ubuntu to make a two-way voice call over local Wi-Fi between:
- **Laptop softphone:** SIP extension `1001`
- **Android softphone (Linphone):** SIP extension `1002`

---

## Environment
- **OS:** Ubuntu 24.04.5 LTS (`noble`)
- **Architecture:** `x86_64`
- **Python:** `3.12.3`
- **LAN IP (Wi-Fi `wlp1s0`):** `192.168.1.5/24`
- **Firewall (`ufw`):** `inactive`

---

## Progress

### Step 1 — Environment Inspection (Done)
- Verified OS, architecture, Python, LAN IP (`192.168.1.5`), and firewall status (`inactive`).
- Confirmed FreeSWITCH was not pre-installed.

### Step 2 — Install FreeSWITCH from Source (In Progress)
- [x] Install build dependencies via `apt`
- [x] Build and install `spandsp`
- [ ] Build and install `sofia-sip` (currently missing from `/usr/local`)
- [ ] Configure, compile, and install FreeSWITCH (`/usr/local/freeswitch`)

#### Next Commands to Run

1. **Install `sofia-sip`:**
   ```bash
   cd /usr/local/src
   sudo git clone --depth 1 https://github.com/freeswitch/sofia-sip.git
   cd sofia-sip
   sudo ./bootstrap.sh
   sudo ./configure
   sudo make -j$(nproc)
   sudo make install
   sudo ldconfig
   ```

2. **Configure, build, and install FreeSWITCH:**
   ```bash
   cd /usr/local/src/freeswitch
   sudo PKG_CONFIG_PATH=/usr/local/lib/pkgconfig ./configure
   sudo make -j$(nproc)
   sudo make install
   sudo make samples
   ```

---

### Upcoming Steps
- **Step 3:** Configure SIP extensions `1001` and `1002`
- **Step 4:** Configure laptop softphone (`1001`) and verify registration
- **Step 5:** Configure Android Linphone (`1002`) using `192.168.1.5` and verify registration
- **Step 6:** Make first voice call (`1001` ↔ `1002`) and verify two-way audio
- **Step 7:** Troubleshooting and validation (SIP signalling & RTP audio)
