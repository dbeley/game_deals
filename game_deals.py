import argparse
import configparser
import logging
import re
import time
from statistics import mean
from urllib.parse import quote_plus

import requests
from howlongtobeatpy import HowLongToBeat

logger = logging.getLogger()
temps_debut = time.time()

PROTONDB_RATINGS = {
    "Platinum": 4,
    "Gold": 3,
    "Silver": 2,
    "Bronze": 1,
    "Borked": 0,
}


def read_config():
    config = configparser.ConfigParser()
    config.read("config.ini")
    return config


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


def get_itad_plain(api_key, appid):
    url = f"https://api.isthereanydeal.com/v02/game/plain/?key={api_key}&shop=steam&game_id=app%2F{appid}&url=&title=&optional="
    result = requests.get(url).json()
    logger.debug(f"{url}: {result}")
    if result and "data" in result:
        if isinstance(result["data"], dict):
            if "plain" in result["data"]:
                return result["data"]["plain"]
    return None


def get_itad_historical_low(api_key, plain, region, country):
    url = f"https://api.isthereanydeal.com/v01/game/lowest/?key={api_key}&plains={plain}&region={region}&country={country}"
    result = requests.get(url).json()
    logger.debug(f"{url}: {result}")
    if result:
        if "price" in result["data"][plain]:
            return {
                "historical_low_price": result["data"][plain]["price"],
                "historical_low_currency": result[".meta"]["currency"],
                "historical_low_shop": result["data"][plain]["shop"]["name"],
            }
    return None


def get_itad_current_price(api_key, appid, plain, region, country):
    url = f"https://api.isthereanydeal.com/v01/game/prices/?key={api_key}&plains={plain}&region={region}&country={country}&shops=steam&added=0"
    result = requests.get(url).json()
    # for some reasons there are sometimes several entries for one game.
    # Get the one with the correct Steam URL.
    correct_result = None
    for x in result["data"][plain]["list"]:
        if str(appid) in x["url"]:
            correct_result = x
    logger.debug(f"{url}: {correct_result}")
    if correct_result:
        return {
            "current_price_price": correct_result["price_new"],
            "current_price_currency": result[".meta"]["currency"],
            "current_price_shop": correct_result["shop"]["name"],
        }
    else:
        return None


def get_itad_infos(api_key, appid):
    # plain is the internal itad id for a game
    plain = get_itad_plain(api_key, appid)
    if plain:
        historical_low = get_itad_historical_low(api_key, plain, "us", "US")
        current_price = get_itad_current_price(api_key, appid, plain, "us", "US")
    else:
        historical_low = None
        current_price = None
    if plain and historical_low and current_price:
        return {
            "appid": appid,
            "plain": plain,
            "historical_low_price": historical_low["historical_low_price"]
            if "historical_low_price" in historical_low
            else None,
            "historical_low_currency": historical_low["historical_low_currency"]
            if "historical_low_currency" in historical_low
            else None,
            "historical_low_shop": historical_low["historical_low_shop"]
            if "historical_low_shop" in historical_low
            else None,
            "current_price_price": current_price["current_price_price"]
            if "current_price_price" in current_price
            else None,
            "current_price_currency": current_price["current_price_currency"]
            if "current_price_currency" in current_price
            else None,
            "current_price_shop": current_price["current_price_shop"]
            if "current_price_shop" in current_price
            else None,
        }
    else:
        return None


# def get_opencritic_id(search):
#     url = f"https://api.opencritic.com/api/game/search?criteria={search}"
#     result = requests.get(url).json()
#     logger.debug(f"opencritic result: {result}")

#     if result:
#         if "API key is required" in result["message"]:
#             return None
#         return result[0]["id"]
#     else:
#         return None


# def get_opencritic_infos(search):
#     opencritic_id = get_opencritic_id(search)
#     if opencritic_id:
#         url = f"https://api.opencritic.com/api/game/{opencritic_id}"
#         result = requests.get(url).json()

#         return {
#             "opencritic_tier": result["tier"],
#             "opencritic_median_score": result["medianScore"],
#             "opencritic_reviews_number": result["numReviews"],
#         }
#     return None


def get_howlongtobeat_infos(search):
    result = HowLongToBeat().search(search)
    if result:
        return {
            "howlongtobeat_url": result[0].game_web_link,
            "howlongtobeat_main": result[0].main_story,
            "howlongtobeat_main_extra": result[0].main_extra,
            "howlongtobeat_completionist": result[0].completionist,
        }
    return None


def get_protondb_infos(appid):
    # TODO
    url = f"https://protondb.max-p.me/games/{appid}/reports"
    protondb_url = f"https://www.protondb.com/app/{appid}"
    result = requests.get(url).json()
    mean_score = 0
    if len(result) > 0:
        tiers = [x["rating"] for x in result]
        mean_score = int(round(mean([PROTONDB_RATINGS[x] for x in tiers]), 0))
    rating = list(PROTONDB_RATINGS.keys())[
        list(PROTONDB_RATINGS.values()).index(mean_score)
    ]
    return {"protondb_url": protondb_url, "protondb_rating": rating}


def get_metacritic_info(game_name, interactive=True):
    """Get Metacritic score and review count"""
    try:
        # Search for game
        search_query = quote_plus(game_name)

        logger.debug(f"Searching Metacritic for: {game_name}")
        # Note: Metacritic requires scraping or API key. This is a placeholder.
        # You may need to manually provide data or use a different approach

        if interactive:
            print(f"\n[Metacritic] Could not auto-fetch for '{game_name}'")
            print(f"Search URL: https://www.metacritic.com/search/{search_query}/")
            score = input("Enter Metacritic score (or press Enter to skip): ").strip()
            count = input("Enter number of reviews (or press Enter to skip): ").strip()

            if score and count:
                return {
                    "metacritic_score": int(score),
                    "metacritic_count": int(count),
                    "metacritic_url": f"https://www.metacritic.com/search/{search_query}/",
                }
        return None
    except Exception as e:
        logger.error(f"Error fetching Metacritic data: {e}")
        return None


def get_igdb_info(game_name, api_key=None, interactive=True):
    """Get IGDB rating and review count"""
    try:
        if not api_key:
            logger.debug("IGDB API key not provided")
            if interactive:
                print(f"\n[IGDB] No API key configured for '{game_name}'")
                print("Get API key at: https://api.igdb.com/")
                print(
                    f"Search manually: https://www.igdb.com/search?q={quote_plus(game_name)}"
                )
                rating = input(
                    "Enter IGDB rating 0-100 (or press Enter to skip): "
                ).strip()
                count = input(
                    "Enter number of ratings (or press Enter to skip): "
                ).strip()

                if rating and count:
                    return {
                        "igdb_rating": float(rating),
                        "igdb_count": int(count),
                        "igdb_url": f"https://www.igdb.com/search?q={quote_plus(game_name)}",
                    }
            return None

        # If API key exists, make actual API call
        # This would require OAuth2 implementation
        logger.debug("IGDB API implementation needed")
        return None
    except Exception as e:
        logger.error(f"Error fetching IGDB data: {e}")
        return None


def get_backloggd_info(game_name, interactive=True):
    """Get Backloggd rating"""
    try:
        logger.debug(f"Searching Backloggd for: {game_name}")

        if interactive:
            print(f"\n[Backloggd] Search for '{game_name}'")
            print(
                f"Search URL: https://www.backloggd.com/search/?q={quote_plus(game_name)}"
            )
            rating = input(
                "Enter Backloggd rating 0-5 (or press Enter to skip): "
            ).strip()
            count = input("Enter number of ratings (or press Enter to skip): ").strip()

            if rating and count:
                return {
                    "backloggd_rating": float(rating),
                    "backloggd_count": int(count),
                    "backloggd_url": f"https://www.backloggd.com/search/?q={quote_plus(game_name)}",
                }
        return None
    except Exception as e:
        logger.error(f"Error fetching Backloggd data: {e}")
        return None


def get_grouvee_info(game_name, interactive=True):
    """Get Grouvee rating"""
    try:
        logger.debug(f"Searching Grouvee for: {game_name}")

        if interactive:
            print(f"\n[Grouvee] Search for '{game_name}'")
            print(
                f"Search URL: https://www.grouvee.com/search/?q={quote_plus(game_name)}"
            )
            rating = input(
                "Enter Grouvee rating 0-5 (or press Enter to skip): "
            ).strip()
            count = input("Enter number of ratings (or press Enter to skip): ").strip()

            if rating and count:
                return {
                    "grouvee_rating": float(rating),
                    "grouvee_count": int(count),
                    "grouvee_url": f"https://www.grouvee.com/search/?q={quote_plus(game_name)}",
                }
        return None
    except Exception as e:
        logger.error(f"Error fetching Grouvee data: {e}")
        return None


def get_glitchwave_info(game_name, interactive=True):
    """Get Glitchwave rating"""
    try:
        logger.debug(f"Searching Glitchwave for: {game_name}")

        if interactive:
            print(f"\n[Glitchwave] Search for '{game_name}'")
            print(
                f"Search URL: https://glitchwave.com/search/?q={quote_plus(game_name)}"
            )
            rating = input(
                "Enter Glitchwave rating 0-5 (or press Enter to skip): "
            ).strip()
            count = input("Enter number of ratings (or press Enter to skip): ").strip()

            if rating and count:
                return {
                    "glitchwave_rating": float(rating),
                    "glitchwave_count": int(count),
                    "glitchwave_url": f"https://glitchwave.com/search/?q={quote_plus(game_name)}",
                }
        return None
    except Exception as e:
        logger.error(f"Error fetching Glitchwave data: {e}")
        return None


def get_openscore_info(game_name, interactive=True):
    """Get OpenScore (OpenCritic) rating"""
    try:
        logger.debug(f"Searching OpenScore for: {game_name}")

        if interactive:
            print(f"\n[OpenScore/OpenCritic] Search for '{game_name}'")
            print(
                f"Search URL: https://opencritic.com/search?q={quote_plus(game_name)}"
            )
            rating = input(
                "Enter OpenCritic score 0-100 (or press Enter to skip): "
            ).strip()
            count = input("Enter number of reviews (or press Enter to skip): ").strip()

            if rating and count:
                return {
                    "openscore_rating": float(rating),
                    "openscore_count": int(count),
                    "openscore_url": f"https://opencritic.com/search?q={quote_plus(game_name)}",
                }
        return None
    except Exception as e:
        logger.error(f"Error fetching OpenScore data: {e}")
        return None


def get_game_infos(urls, interactive=True):
    config = read_config()
    itad_api = (
        config["ITAD"]["api_key"] if config.has_option("ITAD", "api_key") else None
    )
    igdb_api = (
        config["IGDB"]["api_key"]
        if config.has_section("IGDB") and config.has_option("IGDB", "api_key")
        else None
    )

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

                # ITAD
                itad_infos = None
                if itad_api:
                    itad_infos = get_itad_infos(itad_api, appid)
                    logger.debug(f"ITAD: {itad_infos}")

                # HowLongToBeat
                howlongtobeat_infos = get_howlongtobeat_infos(game_name)
                logger.debug(f"HowLongToBeat: {howlongtobeat_infos}")

                # ProtonDB
                protondb_infos = None
                try:
                    protondb_infos = get_protondb_infos(appid)
                    logger.debug(f"ProtonDB: {protondb_infos}")
                except Exception:
                    logger.debug("ProtonDB fetch failed")

                # New rating sources
                metacritic_infos = get_metacritic_info(game_name, interactive)
                logger.debug(f"Metacritic: {metacritic_infos}")

                igdb_infos = get_igdb_info(game_name, igdb_api, interactive)
                logger.debug(f"IGDB: {igdb_infos}")

                backloggd_infos = get_backloggd_info(game_name, interactive)
                logger.debug(f"Backloggd: {backloggd_infos}")

                grouvee_infos = get_grouvee_info(game_name, interactive)
                logger.debug(f"Grouvee: {grouvee_infos}")

                glitchwave_infos = get_glitchwave_info(game_name, interactive)
                logger.debug(f"Glitchwave: {glitchwave_infos}")

                openscore_infos = get_openscore_info(game_name, interactive)
                logger.debug(f"OpenScore: {openscore_infos}")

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
                        "metacritic": metacritic_infos,
                        "igdb": igdb_infos,
                        "backloggd": backloggd_infos,
                        "grouvee": grouvee_infos,
                        "glitchwave": glitchwave_infos,
                        "openscore": openscore_infos,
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

    # Metacritic
    metacritic_format = ""
    if game_info.get("metacritic") and game_info["metacritic"]:
        score = game_info["metacritic"].get("metacritic_score", "")
        count = game_info["metacritic"].get("metacritic_count", "")
        url_mc = game_info["metacritic"].get("metacritic_url", "")
        if score and count and url_mc:
            metacritic_format = f"[{score}/100 ({count})]({url_mc})"

    # IGDB
    igdb_format = ""
    if game_info.get("igdb") and game_info["igdb"]:
        rating = game_info["igdb"].get("igdb_rating", "")
        count = game_info["igdb"].get("igdb_count", "")
        url_igdb = game_info["igdb"].get("igdb_url", "")
        if rating and count and url_igdb:
            igdb_format = f"[{rating}/100 ({count})]({url_igdb})"

    # Backloggd
    backloggd_format = ""
    if game_info.get("backloggd") and game_info["backloggd"]:
        rating = game_info["backloggd"].get("backloggd_rating", "")
        count = game_info["backloggd"].get("backloggd_count", "")
        url_bl = game_info["backloggd"].get("backloggd_url", "")
        if rating and count and url_bl:
            backloggd_format = f"[{rating}/5 ({count})]({url_bl})"

    # Grouvee
    grouvee_format = ""
    if game_info.get("grouvee") and game_info["grouvee"]:
        rating = game_info["grouvee"].get("grouvee_rating", "")
        count = game_info["grouvee"].get("grouvee_count", "")
        url_gr = game_info["grouvee"].get("grouvee_url", "")
        if rating and count and url_gr:
            grouvee_format = f"[{rating}/5 ({count})]({url_gr})"

    # Glitchwave
    glitchwave_format = ""
    if game_info.get("glitchwave") and game_info["glitchwave"]:
        rating = game_info["glitchwave"].get("glitchwave_rating", "")
        count = game_info["glitchwave"].get("glitchwave_count", "")
        url_gw = game_info["glitchwave"].get("glitchwave_url", "")
        if rating and count and url_gw:
            glitchwave_format = f"[{rating}/5 ({count})]({url_gw})"

    # OpenScore
    openscore_format = ""
    if game_info.get("openscore") and game_info["openscore"]:
        rating = game_info["openscore"].get("openscore_rating", "")
        count = game_info["openscore"].get("openscore_count", "")
        url_os = game_info["openscore"].get("openscore_url", "")
        if rating and count and url_os:
            openscore_format = f"[{rating}/100 ({count})]({url_os})"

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
        f"|{metacritic_format}"
        f"|{igdb_format}"
        f"|{backloggd_format}"
        f"|{grouvee_format}"
        f"|{glitchwave_format}"
        f"|{openscore_format}"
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
        "|[Metacritic](https://www.metacritic.com/)"
        "|[IGDB](https://www.igdb.com/)"
        "|[Backloggd](https://www.backloggd.com/)"
        "|[Grouvee](https://www.grouvee.com/)"
        "|[Glitchwave](https://glitchwave.com/)"
        "|[OpenCritic](https://opencritic.com/)"
        "|[ProtonDB](https://www.protondb.com/)"
        "|"
    )
    separator = "|:-|:-|:-|:-|:-|:-|:-|:-|:-|:-|:-|:-|:-|:-|:-|"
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
