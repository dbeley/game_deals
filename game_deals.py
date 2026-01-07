import argparse
import logging
import re
import time
from urllib.parse import quote_plus

import requests

logger = logging.getLogger()
temps_debut = time.time()

PROTONDB_RATINGS = {
    "Platinum": 4,
    "Gold": 3,
    "Silver": 2,
    "Bronze": 1,
    "Borked": 0,
}


def create_slug(game_name):
    """Create URL slug from game name"""
    slug = game_name.lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[-\s]+", "-", slug)
    slug = slug.strip("-")
    return slug


def get_manual_input(service_name, game_name, search_url, rating_scale):
    """Prompt user for manual input - displays search URL for user to check manually"""
    print(f"\n[{service_name}] Please check manually for '{game_name}'")
    print(f"Search URL: {search_url}")
    print("Click the URL above to search, then enter the data below.")

    # Determine the field names based on service
    service_key = service_name.lower().replace(" ", "").replace("/", "")

    # Special cases for field naming
    if service_key == "opencritic":
        service_key = "openscore"

    if service_key in ["metacritic", "igdb", "openscore"]:
        rating_field = (
            f"{service_key}_score"
            if service_key == "metacritic"
            else f"{service_key}_rating"
        )
        count_field = f"{service_key}_count"
    elif service_key == "howlongtobeat":
        # HowLongToBeat has different fields
        main = input("Enter main story hours (or press Enter to skip): ").strip()
        main_extra = input("Enter main+extra hours (or press Enter to skip): ").strip()
        completionist = input(
            "Enter completionist hours (or press Enter to skip): "
        ).strip()

        if main or main_extra or completionist:
            result = {"howlongtobeat_url": search_url}
            if main:
                result["howlongtobeat_main"] = float(main.replace(",", "."))
            if main_extra:
                result["howlongtobeat_main_extra"] = float(main_extra.replace(",", "."))
            if completionist:
                result["howlongtobeat_completionist"] = float(
                    completionist.replace(",", ".")
                )
            return result
        return None
    else:
        rating_field = f"{service_key}_rating"
        count_field = f"{service_key}_count"

    rating = input(
        f"Enter {service_name} rating {rating_scale} (or press Enter to skip): "
    ).strip()
    count = input("Enter number of reviews/ratings (or press Enter to skip): ").strip()

    if rating and count:
        return {
            rating_field: float(rating.replace(",", "."))
            if "." in rating or "," in rating
            else int(rating),
            count_field: int(count),
            f"{service_key}_url": search_url,
        }
    return None


def get_manual_itad_input(game_name, appid):
    """Prompt user for manual ITAD price input"""
    print(f"\n[IsThereAnyDeal] Please check manually for '{game_name}'")
    print("Search URL: https://isthereanydeal.com/")
    print(f"Steam Store URL: https://store.steampowered.com/app/{appid}/")
    print("Search for the game on ITAD, then enter the pricing data below.")

    current_price = input(
        "Enter current Steam price (e.g., 19.99) (or press Enter to skip): "
    ).strip()
    current_currency = input(
        "Enter currency (e.g., USD, EUR) (or press Enter to skip): "
    ).strip()
    historical_low = input(
        "Enter historical lowest price (e.g., 9.99) (or press Enter to skip): "
    ).strip()
    historical_currency = input(
        "Enter historical low currency (or press Enter to skip): "
    ).strip()
    historical_shop = input(
        "Enter shop name for historical low (or press Enter to skip): "
    ).strip()

    if (
        current_price
        and current_currency
        and historical_low
        and historical_currency
        and historical_shop
    ):
        return {
            "appid": appid,
            "plain": None,
            "current_price_price": float(current_price.replace(",", ".")),
            "current_price_currency": current_currency,
            "current_price_shop": "Steam",
            "historical_low_price": float(historical_low.replace(",", ".")),
            "historical_low_currency": historical_currency,
            "historical_low_shop": historical_shop,
        }
    return None


def get_appid_from_steam_url(url):
    """Extract Steam App ID from URL or return the ID if already a number"""
    # Check if it's already just a numeric ID
    if isinstance(url, int) or (isinstance(url, str) and url.strip().isdigit()):
        return int(url)

    # Try to extract from URL
    try:
        # Handle both /app/ and /sub/ URLs
        match = re.search(r"/(app|sub)/(\d+)", url)
        if match:
            return int(match.group(2))
        return int(url.split("/")[4])
    except Exception as e:
        logger.error(f"{url} is not a correct Steam URL or ID : {e}.")
        return None


def get_steam_info(appid):
    url_info_game = f"http://store.steampowered.com/api/appdetails?appids={appid}"
    info_dict = requests.get(url_info_game).json()
    info_dict_data = info_dict[str(appid)]["data"]

    url_reviews = (
        f"https://store.steampowered.com/appreviews/{appid}?json=1&language=all"
    )
    reviews_dict = requests.get(url_reviews).json()
    reviews_dict_data = reviews_dict["query_summary"]
    if info_dict_data and reviews_dict_data:
        return {
            "appid": appid,
            "name": info_dict_data["name"] if "name" in info_dict_data else None,
            "platforms": ", ".join(
                [k.title() for k, v in info_dict_data["platforms"].items() if v]
            )
            if "platforms" in info_dict_data
            else None,
            "release_date": info_dict_data["release_date"]
            if "release_date" in info_dict_data
            else None,
            "review_score_desc": reviews_dict_data["review_score_desc"]
            if "review_score_desc" in reviews_dict_data
            else None,
            "total_positive": reviews_dict_data["total_positive"]
            if "total_positive" in reviews_dict_data
            else None,
            "total_reviews": reviews_dict_data["total_reviews"]
            if "total_reviews" in reviews_dict_data
            else None,
        }
    else:
        logger.error(f"Couldn't retrieve Steam infos for game {appid}.")
        return None


def get_itad_infos(appid, game_name, interactive=True):
    """Get ITAD pricing info via manual input"""
    if interactive:
        return get_manual_itad_input(game_name, appid)
    return None


def get_howlongtobeat_infos(search, interactive=True):
    if interactive:
        return get_manual_input(
            "HowLongToBeat",
            search,
            f"https://howlongtobeat.com/?q={quote_plus(search)}",
            "hours",
        )
    return None


def get_protondb_infos(appid, interactive=True):
    """Get ProtonDB rating via manual input"""
    protondb_url = f"https://www.protondb.com/app/{appid}"

    if interactive:
        print(f"\n[ProtonDB] Please check manually for app {appid}")
        print(f"ProtonDB URL: {protondb_url}")
        print("Click the URL above and check the rating tier badge.")
        print("Enter the corresponding number:")
        print("  1 = Platinum")
        print("  2 = Gold")
        print("  3 = Silver")
        print("  4 = Bronze")
        print("  5 = Borked")

        rating_input = input("Enter rating (1-5) (or press Enter to skip): ").strip()

        rating_map = {
            "1": "Platinum",
            "2": "Gold",
            "3": "Silver",
            "4": "Bronze",
            "5": "Borked",
        }

        if rating_input in rating_map:
            rating = rating_map[rating_input]
            return {"protondb_url": protondb_url, "protondb_rating": rating}

    return None


def get_backloggd_info(game_name, interactive=True):
    """Get Backloggd rating"""
    if interactive:
        return get_manual_input(
            "Backloggd",
            game_name,
            f"https://backloggd.com/search/games/{quote_plus(game_name)}",
            "0-5",
        )
    return None


def get_game_infos(urls, interactive=True):
    list_game_infos = []
    for url in urls:
        logger.info(f"Processing {url}.")
        appid = get_appid_from_steam_url(url)
        if appid:
            # Steam
            steam_infos = get_steam_info(appid)
            logger.debug(f"Steam: {steam_infos}")
            if steam_infos:
                game_name = steam_infos["name"]

                # ITAD - Manual input
                itad_infos = get_itad_infos(appid, game_name, interactive)
                logger.debug(f"ITAD: {itad_infos}")

                # HowLongToBeat
                howlongtobeat_infos = get_howlongtobeat_infos(game_name, interactive)
                logger.debug(f"HowLongToBeat: {howlongtobeat_infos}")

                # ProtonDB - Manual input
                protondb_infos = get_protondb_infos(appid, interactive)
                logger.debug(f"ProtonDB: {protondb_infos}")

                # Backloggd
                backloggd_infos = get_backloggd_info(game_name, interactive)
                logger.debug(f"Backloggd: {backloggd_infos}")

                list_game_infos.append(
                    {
                        "appid": appid,
                        "url": f"https://store.steampowered.com/app/{appid}/"
                        if isinstance(url, int) or url.strip().isdigit()
                        else url,
                        "steam": steam_infos,
                        "itad": itad_infos,
                        "howlongtobeat": howlongtobeat_infos,
                        "protondb": protondb_infos,
                        "backloggd": backloggd_infos,
                    }
                )

    return list_game_infos


def parse_release_date(release_date):
    """Transform '4 Feb, 2021' to '2021-02-04'"""
    months = {
        "Jan": "01",
        "Feb": "02",
        "Mar": "03",
        "Apr": "04",
        "MAY": "05",
        "May": "05",
        "Jun": "06",
        "Jul": "07",
        "Aug": "08",
        "Sep": "09",
        "Oct": "10",
        "Nov": "11",
        "Dec": "12",
        # Sometimes the steam API returns date in other languages
        "июн": "06",
        "июл": "07",
        "października": "10",
        "sierpnia": "08",
        "авг": "08",
        "мая": "03",
        "ноя": "11",
        "окт": "10",
        "сен": "09",
        "фев": "02",
        "янв": "01",
        "年": "01",
    }

    logger.debug(f"Parsing date {release_date}...")
    tokens = release_date.replace(".", "").replace(",", "").split(" ")
    return "-".join([tokens[2], months[tokens[1]], tokens[0].zfill(2)])


def format_game_info(game_info):
    percentage_reviews = round(
        game_info["steam"]["total_positive"]
        / game_info["steam"]["total_reviews"]
        * 100,
        2,
    )
    release_date = (
        f"{parse_release_date(game_info['steam']['release_date']['date'])}"
        if "date" in game_info["steam"]["release_date"]
        else ""
    )
    platforms = game_info["steam"]["platforms"]
    name = game_info["steam"]["name"]
    url = game_info["url"]
    review_score_desc = game_info["steam"]["review_score_desc"]
    total_reviews = game_info["steam"]["total_reviews"]

    if game_info["itad"]:
        current_price = (
            (
                f"{round(game_info['itad']['current_price_price'], 2)}"
                f" {game_info['itad']['current_price_currency']}"
            )
            if game_info["itad"]["current_price_price"]
            and game_info["itad"]["current_price_currency"]
            and game_info["itad"]["current_price_shop"]
            else " "
        )
        historical_low = (
            (
                f"{round(game_info['itad']['historical_low_price'], 2)}"
                f" {game_info['itad']['historical_low_currency']}"
                f" @{game_info['itad']['historical_low_shop']}"
            )
            if game_info["itad"]["historical_low_price"]
            and game_info["itad"]["historical_low_currency"]
            and game_info["itad"]["historical_low_shop"]
            else " "
        )
    else:
        current_price = ""
        historical_low = ""

    if game_info["howlongtobeat"]:
        howlongtobeat_main = (
            game_info["howlongtobeat"]["howlongtobeat_main"]
            if "howlongtobeat" in game_info
            and "howlongtobeat_main" in game_info["howlongtobeat"]
            and game_info["howlongtobeat"]["howlongtobeat_main"] not in [-1]
            else ""
        )
        howlongtobeat_url = (
            game_info["howlongtobeat"]["howlongtobeat_url"]
            if "howlongtobeat" in game_info
            and "howlongtobeat_url" in game_info["howlongtobeat"]
            and game_info["howlongtobeat"]["howlongtobeat_url"]
            else ""
        )
        howlongtobeat_format = (
            f"[{howlongtobeat_main}h]({howlongtobeat_url})"
            if howlongtobeat_main != "" and howlongtobeat_url != ""
            else ""
        )
    else:
        howlongtobeat_format = ""

    # Backloggd
    backloggd_format = ""
    if game_info.get("backloggd") and game_info["backloggd"]:
        rating = game_info["backloggd"].get("backloggd_rating", "")
        count = game_info["backloggd"].get("backloggd_count", "")
        url_bl = game_info["backloggd"].get("backloggd_url", "")
        if rating and count and url_bl:
            backloggd_format = f"[{rating}/5 ({count})]({url_bl})"

    # ProtonDB
    protondb_format = ""
    if game_info.get("protondb") and game_info["protondb"]:
        rating = game_info["protondb"].get("protondb_rating", "")
        url_pdb = game_info["protondb"].get("protondb_url", "")
        if rating and url_pdb:
            protondb_format = f"[{rating}]({url_pdb})"

    return (
        f"|[{name}]({url})"
        f"|{total_reviews}"
        f"|{percentage_reviews}% ({review_score_desc})"
        f"|{release_date}"
        f"|{current_price}"
        f"|{historical_low}"
        f"|{platforms}"
        f"|{howlongtobeat_format}"
        f"|{backloggd_format}"
        f"|{protondb_format}"
        f"|"
    )


def get_game_info_for_url(url, game_infos):
    """Find game info by matching URL or appid"""
    # Normalize the input URL/ID
    input_appid = get_appid_from_steam_url(url)

    for i in game_infos:
        game_appid = i.get("appid")
        if game_appid == input_appid:
            return i
        if i["url"] == url:
            return i
    return None


def create_output(game_infos, file_content):
    content = []
    header = (
        "|Game"
        "|Steam Reviews: Number"
        "|Steam Reviews: Score"
        "|Release Date"
        "|Steam Price"
        "|Historic Lowest Price"
        "|Platforms"
        "|[HowLongToBeat](https://howlongtobeat.com/)"
        "|[Backloggd](https://www.backloggd.com/)"
        "|[ProtonDB](https://www.protondb.com/)"
        "|"
    )
    separator = "|:-|:-|:-|:-|:-|:-|:-|:-|:-|:-|"
    if not any(len(x) > 1 for x in file_content):
        content = [format_game_info(x) for x in game_infos]
        content.insert(0, separator)
        content.insert(0, header)
    # new format with tiers
    else:
        for line in file_content:
            if len(line) > 2:
                raise ValueError("Wrong format, check the example file for reference")
            if len(line) == 2:
                content.append(f"**{line[0].replace('_', ' ')} - {line[1]}**\n")
                content.append(header)
                content.append(separator)
            else:
                game_info = get_game_info_for_url(line[0], game_infos)
                if game_info:
                    content.append(format_game_info(game_info))
                else:
                    logger.warning(
                        f"Wasn't able to retrieve data for {line} in game_info."
                    )
    return "\n".join(content)


def main():
    args = parse_args()

    if args.games:
        file_content = [[x.strip()] for x in args.games]
    elif args.file:
        with open(args.file) as f:
            file_content = [x.strip().split(" ") for x in f.readlines()]
    else:
        logger.error("Either --games or file argument must be provided.")
        return

    interactive = not args.no_interactive
    game_infos = get_game_infos(
        [x[0] for x in file_content if len(x) == 1], interactive=interactive
    )
    output = create_output(game_infos, file_content)

    output_filename = f"{int(time.time())}_game_deals.txt"
    with open(output_filename, "w") as f:
        f.write(output)

    logger.info(f"Output written to: {output_filename}")
    logger.info("Runtime : %.2f seconds." % (time.time() - temps_debut))

    print("\n" + "=" * 80)
    print("OUTPUT (ready to copy-paste):")
    print("=" * 80 + "\n")
    print(output)
    print("\n" + "=" * 80)


def parse_args():
    format = "%(levelname)s :: %(message)s"
    parser = argparse.ArgumentParser(description="Game Overview Table")
    parser.add_argument(
        "--debug",
        help="Display debugging information.",
        action="store_const",
        dest="loglevel",
        const=logging.DEBUG,
        default=logging.INFO,
    )
    parser.add_argument(
        "--no-interactive",
        help="Disable interactive prompts for missing data.",
        action="store_true",
        default=False,
    )
    parser.add_argument(
        "-g",
        "--games",
        nargs="+",
        type=str,
        help="Steam URLs or App IDs to process (space-separated).",
    )
    parser.add_argument(
        "file",
        nargs="?",
        type=str,
        help="File containing Steam URLs or App IDs (one per line).",
    )
    args = parser.parse_args()

    logging.basicConfig(level=args.loglevel, format=format)
    return args


if __name__ == "__main__":
    main()
