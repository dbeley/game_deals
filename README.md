# game_deals

This script creates a formatted Reddit markdown table from a list of Steam games with multiple rating indicators coming from different sources.

## Features

- **Steam Integration**: Reviews, pricing, release dates, platform support
- **Price Tracking**: Current and historical lowest prices via IsThereAnyDeal
- **Quality Indicators**:
  - Metacritic scores and review counts
  - IGDB ratings and counts
  - Backloggd community ratings
  - Grouvee ratings
  - Glitchwave scores
  - OpenCritic/OpenScore ratings
  - HowLongToBeat completion times
  - ProtonDB Linux compatibility ratings

## Requirements

- Python 3.x
- requests
- howlongtobeatpy

## Installation

1. Install Python and required libraries:
```bash
pip install -r requirements.txt
```

2. Clone the repo
3. Check usage:
```bash
python game_deals.py -h
```

## Configuration

### IsThereAnyDeal (Required for pricing)
- Create an API key on https://isthereanydeal.com/dev/app/
- Copy `config_example.ini` to `config.ini`
- Replace `ITAD_API_KEY_HERE` with your API key

### IGDB (Optional, for automated IGDB ratings)
- Get API key at: https://api.igdb.com/
- Add to `config.ini` under `[IGDB]` section
- Without API key, you'll be prompted to enter data manually in interactive mode

## Usage

### Input Format

Create a text file with Steam URLs or App IDs (one per line):

**Using URLs:**
```
https://store.steampowered.com/app/466560/Northgard/
https://store.steampowered.com/app/1080110/F1_2020/
https://store.steampowered.com/app/588650/Dead_Cells/
```

**Using Steam App IDs (NEW):**
```
466560
1080110
588650
```

**Mixed format also works:**
```
https://store.steampowered.com/app/466560/Northgard/
1080110
588650
```

### With Tiers/Categories

You can organize games into tiers (see `example-with-tiers.txt`):

```
Tier_1 1€
https://store.steampowered.com/app/332200/Axiom_Verge/
BTA ~4,50€
https://store.steampowered.com/app/481510/Night_in_the_Woods/
Tier_3 9€
1145360
```

### Running the Script

**Using a file (interactive mode - default):**
```bash
python game_deals.py example.txt
```
You'll be prompted to manually enter ratings for sources without API access.

**Using CLI arguments directly:**
```bash
python game_deals.py --games 466560 1080110 588650
```
Or with URLs:
```bash
python game_deals.py -g https://store.steampowered.com/app/466560/Northgard/ 1080110
```

**Non-interactive mode:**
```bash
python game_deals.py --no-interactive example.txt
```
Skips all prompts and uses only automated data sources.

**Debug mode:**
```bash
python game_deals.py --debug example.txt
```

### Output

Creates a file named `TIMESTAMP_game_deals.txt` with a markdown table containing all collected data.

## Credits

- [Steam](https://store.steampowered.com/)
- [IsThereAnyDeal](https://isthereanydeal.com/)
- [Metacritic](https://www.metacritic.com/)
- [IGDB](https://www.igdb.com/)
- [Backloggd](https://www.backloggd.com/)
- [Grouvee](https://www.grouvee.com/)
- [Glitchwave](https://glitchwave.com/)
- [OpenCritic](https://opencritic.com/)
- [HowLongToBeat](https://howlongtobeat.com/)
- [ProtonDB](https://www.protondb.com/)
