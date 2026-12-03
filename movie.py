import json
import re
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
import requests
from fake_useragent import UserAgent


def fetch_soup(url: str):
    try:
        ua = UserAgent().random
    except Exception:
        ua = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )

    headers = {
        "User-Agent": ua,
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            print(f"[Debug] HTTP {response.status_code} for {url}")
            return None
        return BeautifulSoup(response.text, "html.parser")
    except requests.RequestException as exc:
        print(f"[Debug] Request error: {exc}")
        return None


def extract_json_ld(soup: BeautifulSoup) -> dict:
    for script in soup.find_all("script", type="application/ld+json"):
        if not script.string:
            continue
        try:
            data = json.loads(script.string)
            if isinstance(data, dict) and data.get("@type") in ("Movie", "TVSeries"):
                return data
        except json.JSONDecodeError:
            continue
    return {}


def names_from_people(people) -> list[str]:
    if not people:
        return ["Not available"]
    if isinstance(people, dict):
        people = [people]
    names = []
    for person in people:
        if isinstance(person, dict) and person.get("name"):
            names.append(person["name"])
    return names if names else ["Not available"]


def getMovieDetails(movieName: str):
    clean_name = movieName.strip()
    if not clean_name:
        return None

    base_url = "https://www.imdb.com"
    search_url = f"{base_url}/find/?q={quote_plus(clean_name)}&s=tt"
    soup = fetch_soup(search_url)
    if soup is None:
        return None

    # Find first title link (/title/tt...)
    link_tag = soup.find("a", href=re.compile(r"^/title/tt\d+/"))
    if link_tag is None:
        return None

    movie_path = link_tag["href"].split("?")[0]
    movie_url = f"{base_url}{movie_path}"
    detail_soup = fetch_soup(movie_url)
    if detail_soup is None:
        return None

    ld = extract_json_ld(detail_soup)

    h1_tag = detail_soup.find("h1", {"data-testid": "hero__pageTitle"})
    title = (
        ld.get("name")
        or (h1_tag.get_text(strip=True) if h1_tag else clean_name)
    )

    date_published = ld.get("datePublished", "Not available")
    year = date_published[:4] if len(date_published) >= 4 and date_published[:4].isdigit() else "Not available"

    genres = ld.get("genre")
    if isinstance(genres, str):
        genres = [genres]
    elif not isinstance(genres, list) or not genres:
        genres = ["Not available"]

    agg_rating = ld.get("aggregateRating") or {}
    rating_val = agg_rating.get("ratingValue")
    rating_count = agg_rating.get("ratingCount")
    if rating_val is not None:
        rating = f"{rating_val}/10 ({rating_count} votes)" if rating_count else f"{rating_val}/10"
    else:
        rating = "Not yet rated"

    duration = ld.get("duration", "Not available")
    directors = names_from_people(ld.get("director"))
    writers = names_from_people(ld.get("creator"))
    cast = names_from_people(ld.get("actor"))

    plot_tag = detail_soup.find("span", {"data-testid": "plot-l"})
    plot = ld.get("description") or (plot_tag.get_text(strip=True) if plot_tag else "Not available")

    return {
        "name": title,
        "year": year,
        "rating": rating,
        "runtime": duration,
        "release_date": date_published,
        "genres": genres,
        "directors": directors,
        "writers": writers,
        "cast": cast,
        "plot": plot,
    }


def main():
    movieName = input("Enter the movie name : \n")
    movieDetails = getMovieDetails(movieName)
    if movieDetails is None:
        print("No movie found with given name!!!!!")
        quit()

    print(f"\n{movieDetails['name']} ({movieDetails['year']})")
    print("Rating:", movieDetails["rating"])
    print("Runtime:", movieDetails["runtime"])
    print("Release Date:", movieDetails["release_date"])
    print("Genres:", ", ".join(movieDetails["genres"]))
    print("Director:", ", ".join(movieDetails["directors"]))
    print("Writer:", ", ".join(movieDetails["writers"]))
    print("Cast:", ", ".join(movieDetails["cast"]))
    print("Plot Summary:\n", movieDetails["plot"])


if __name__ == "__main__":
    main()
