# game_deals

This script creates a formatted Reddit markdown table from a list of Steam games with multiple rating indicators coming from different sources.

## Features

- **Steam Integration**: Reviews, pricing, release dates, platform support (automated)
- **Price Tracking**: Current and historical lowest prices (manual input via IsThereAnyDeal)
- **Quality Indicators**:
  - Backloggd community ratings (manual input)
  - HowLongToBeat completion times (manual input)
  - ProtonDB Linux compatibility ratings (manual input)

**Note**: Due to bot protection and unreliable APIs, all data sources (except Steam) now display search URLs for you to click and manually enter the data.

## Requirements

- Python 3.x
- requests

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

No API keys are required. All data sources (except Steam and ProtonDB) use manual input.

You can optionally create a `config.ini` file (copy from `config_example.ini`) but it's no longer necessary.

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
The script will display search URLs for each rating source. Click the URL, check the data on the website, and enter it manually when prompted.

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
Skips all manual input prompts and uses only automated data sources (Steam only).

**Debug mode:**
```bash
python game_deals.py --debug example.txt
```

### Output

Creates a file named `TIMESTAMP_game_deals.txt` with a markdown table containing all collected data.

## Credits

- [Steam](https://store.steampowered.com/)
- [IsThereAnyDeal](https://isthereanydeal.com/)
- [Backloggd](https://www.backloggd.com/)
- [HowLongToBeat](https://howlongtobeat.com/)
- [ProtonDB](https://www.protondb.com/)
