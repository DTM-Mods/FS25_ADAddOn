<p align="center">
  <a href="https://github.com/DTM-Mods"><img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/dtm-header.jpg" alt="DTM Mods by PropaineX & Fennell" width="100%"></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/icons/FS25_ADAddOn.png" alt="ADAddOn icon" width="128">
</p>

<h1 align="center">ADAddOn (AutoDrive Add-On)</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Farming%20Simulator-25-2E6B4F" alt="Farming Simulator 25">
  <img src="https://img.shields.io/badge/version-1.8.0.0-D9A441" alt="Version 1.8.0.0">
  <img src="https://img.shields.io/badge/multiplayer-supported-2E6B4F" alt="Multiplayer supported">
  <a href="https://github.com/DTM-Mods"><img src="https://img.shields.io/badge/DTM-Mods-143326" alt="DTM Mods"></a>
</p>

<p align="center">
  <b>More jobs for AutoDrive Overdrive: feeding robots, milk, bales, topping off, refuel and repair, production refills.</b><br>
  <sub>by PropaineX</sub>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/features.jpg" alt="Features" width="100%">
</p>

An add-on for **[AutoDrive Overdrive](https://github.com/DTM-Mods/FS25_AutoDrive)**, the DTM Mods version of AutoDrive. **It needs AutoDrive Overdrive; the original AutoDrive from ModHub won't do.** It puts a green bar with an **ON/OFF button** and a **mode menu** on top of the AutoDrive window.

Use AutoDrive's **Pickup and Deliver** mode as usual: the 1st target is where it loads, the 2nd target is where it delivers. Pick a mode and switch the button ON.

### Modes

- **Fill Robot - In Stock:** set the 2nd target at a barn with a feeding robot. It fills every bin of the robot with feed from your own silos and productions, exactly what each bin still takes. It never buys: when a feed runs out it says so and goes on to the next bin.
- **Fill Robot $$$:** the same, but when your farm has none of a feed left it buys it.
- **Milk Transport:** moves every milk type from the barn (cow, buffalo, goat, mod milks) to the 2nd target, one type per load.
- **Bale Collection:** with a Courseplay bale collector, AutoDrive takes each full load to the 2nd target, drives back to the field (1st target), and Courseplay carries on until the field is clear.
- **Top It Off:** moves the selected fill type from the loading point to the tip until the tip is full. Each load is only what the tip still takes, so it never overfills. If the loading point runs out it says "Out of ...". If the tip gets full from somewhere else first, it says "Overfill detected."
- **Refuel/Repair:** drives to a diesel refuel point first, then to a workshop, using AutoDrive's own repair and refuel trips. It refuels from your own diesel storage first, then a station of your farm that sells diesel, then the nearest diesel station. Anything already at 95 % condition or fuel is skipped. Afterwards it parks at the AutoDrive parking position if you set one. Diesel only for now.
- **Auto. Prod. Refill:** set the 2nd target at one of your productions (e.g. the vegetable factory). Each trip fills one of its inputs from your own silos and productions, exactly what it still takes. It never buys: when an input runs out it says so and goes on to the next. Several trucks can fill the same production: each one counts what the others are bringing, they spread over the inputs first, and a truck whose input is full moves on to the one that needs the most.

**Several trucks on one job:** in Fill Robot, Milk Transport, Top It Off and Auto. Prod. Refill every truck counts what the others are bringing to the same bin, tip or production and leaves the stock the others are about to load, whatever mode each is in. They spread over the bins, milk types and inputs first, and a truck that would only bring the last load someone else is already bringing says "the other trucks are bringing the rest. Done." instead of driving.

When a job ends, finished or stopped with a message, AutoDrive stops and the button switches itself OFF.

### Requirements

- **[AutoDrive Overdrive](https://github.com/DTM-Mods/FS25_AutoDrive)** (`FS25_AutoDrive.zip` from its latest release); the original AutoDrive won't do
- [Courseplay](https://github.com/DTM-Mods/FS25_Courseplay), for Bale Collection only

### Multiplayer

Works in multiplayer; the jobs run on the server. Every player needs the mod.

<p align="center">
  <img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/license.jpg" alt="License" width="100%">
</p>

MIT, see [LICENSE](LICENSE).

---

<p align="center">
  <a href="https://github.com/DTM-Mods"><img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/dtm-intro.gif" alt="DTM Mods by PropaineX & Fennell" width="420"></a><br>
  <sub>Part of <a href="https://github.com/DTM-Mods">DTM Mods</a> (Designed To Manage) by PropaineX & Fennell</sub><br><br>
  <a href="https://ko-fi.com/dtmmods"><img src="https://img.shields.io/badge/Ko--fi-support%20DTM%20Mods-1F4D3A?logo=kofi&logoColor=F4F1E8" alt="Support DTM Mods on Ko-fi"></a>
  <a href="https://www.paypal.com/donate/?business=dtmmods%40gmail.com&amp;no_recurring=0&amp;item_name=DTM+Mods&amp;currency_code=USD"><img src="https://img.shields.io/badge/PayPal-donate-1F4D3A?logo=paypal&logoColor=F4F1E8" alt="Donate to DTM Mods with PayPal"></a><br>
  <a href="https://www.youtube.com/@DTMMods"><img src="https://img.shields.io/badge/YouTube-videos-1F4D3A?logo=youtube&logoColor=F4F1E8" alt="DTM Mods on YouTube"></a>
  <a href="https://dtmmods.itch.io"><img src="https://img.shields.io/badge/itch.io-our%20mods-1F4D3A?logo=itchdotio&logoColor=F4F1E8" alt="DTM Mods on itch.io"></a>
  <a href="https://www.kingmods.net/en/profile/dtmmods"><img src="https://img.shields.io/badge/KingMods-our%20mods-1F4D3A" alt="DTM Mods on KingMods"></a>
</p>
