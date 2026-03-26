# util.py v0.1.1
#
# Copyright Alan Orth.
#
# SPDX-License-Identifier: GPL-3.0-only
#
# ---
#
# Various helper functions for DSpace Python scripts.
#

import logging
import os
import re
from datetime import datetime, timedelta
from urllib.parse import unquote, urldefrag

import country_converter as coco
import pandas as pd
import pyalex
import requests
import requests_cache

# Create a local logger instance for this module. We don't do any configuration
# because this module might be used elsewhere that will have its own logging
# configuration.
logger = logging.getLogger(__name__)

# We must use the monkey-patching method of requests_cache instead of the more
# clean CachedSession because pyalex can't use the session manager.
requests_cache.install_cache(
    "util-cache", expire_after=timedelta(days=30), allowable_codes=(200, 404)
)

requests_cache.delete(expired=True)

cc = coco.CountryConverter()


def normalize_doi(doi):
    """
    Try to normalize a DOI based on some cases I noticed. Return a clean DOI
    in https://doi.org/10. format, lowercased, and stripped. This relies on
    the regular expression published by Crossref to match the vast majority
    of DOIs they have seen.

    See: https://www.crossref.org/blog/dois-and-matching-regular-expressions/
    """

    if pd.isna(doi):
        return pd.NA

    # fix typo in DOIs like 0.1002/2014WR016668
    if doi.startswith("0."):
        doi = f"1{doi}"

    # Replace %xx escapes with their single-character equivalent. Note, some URLs
    # may be double encoded, which needs more work.
    doi = unquote(doi)

    # Remove fragments like https://doi.org/10.1371/journal.pone.0027275#aff1
    doi = urldefrag(doi).url

    # fix Unicode non-printing characters like in 10.​1007/​s10113-016-0983-6
    doi = re.sub("\u200b", "", doi)

    # Extract the first matching DOI, in case there are multiple. If this doesn't
    # match, the string probably doesn't contain a DOI so we can return it as is.
    try:
        doi = re.findall(r"10.\d{4,9}/[-._;()/:A-Z0-9]+", doi, flags=re.IGNORECASE)[0]
    except IndexError:
        return doi

    # return the normalized DOI, and strip it just in case
    return f"https://doi.org/{doi.lower().strip()}"


def normalize_countries(countries):
    """
    Try to normalize country names to common short names.
    """
    if pd.isna(countries):
        return pd.NA

    # Don't print "Tibet not found in regex" etc
    coco_logger = coco.logging.getLogger()
    coco_logger.setLevel(logging.CRITICAL)

    # Convert to common short names (using a Pandas Series is 4000x faster)
    countries_normalized = cc.pandas_convert(
        series=pd.Series(countries.split("; ")), to="name_short"
    )

    # Reset log level
    coco_logger.setLevel(logger.level)

    countries_normalized = [
        country for country in countries_normalized if country != "not found"
    ]

    return "; ".join(countries_normalized)


# Filter our abstracts so we don't accidentally distribute copyrighted material.
# The exceptions here are if the work is licensed creative commons, or if the
# abstract has been deposited by the publisher in Crossref, since they have an
# agreement allowing you to redistribute them.
#
# See: https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/
def filter_abstracts(row: pd.Series) -> str:
    # If there's no abstract we can return immediately
    if pd.isna(row["Abstract"]):
        return pd.NA

    # If there's no doi we can return immediately
    if pd.notna(row["DOI"]) and row["DOI"].startswith("https://doi.org/10."):
        return row["Abstract"]

    # If the work is Creative Commons we can return immediately
    if pd.notna(row["Usage rights"]) and "CC-" in row["Usage rights"]:
        return row["Abstract"]

    # Check if the abstract is on Crossref
    try:
        request_params = {"mailto": os.environ["EMAIL"]}
    except KeyError:
        request_params = {}

    url = f"https://api.crossref.org/works/{row['DOI']}"

    r = requests.get(url, params=request_params)

    # HTTP 404 here means the DOI is not registered at Crossref
    if not r.ok:
        return pd.NA

    data = r.json()

    try:
        data["message"]["abstract"]
        return row["Abstract"]
    except KeyError:
        pass

    return pd.NA


# Deduplicate subject string by splitting on "; " and re-building in a set. This
# is guaranteed to be unique in Python and should preserve the order as well.
def deduplicate_subjects(subjects: str) -> str:
    if pd.isna(subjects):
        return pd.NA

    seen = set()
    deduped_list = [
        x for x in subjects.split("; ") if x not in seen and not seen.add(x)
    ]

    return "; ".join(deduped_list)


# Determine the publication date as the earlier of the issue date and the online
# date. This is what Crossref does and allows us to have one "Publication date".
# For this to work we need to assume every item has *at least* one of the issue
# or online dates, and they are in YYYY, YYYY-MM, or YYYY-MM-DD format.
def get_publication_date(row: pd.Series) -> str:
    if pd.isna(row["Publication date"]):
        issue_date_dt = False
    else:
        # Clean string just in case there are newlines or something (sigh)
        issue_date = clean_string(row["Publication date"])
        issue_date_dt = False

        # Strip some weird characters from some dates like "[2014]" I've seen in
        # one repository (sigh).
        issue_date = issue_date.strip("[]")

        # Split the item date on "-" to see what format we need to
        # use to create the datetime object.
        if len(issue_date.split("-")) == 1:
            issue_date_dt = datetime.strptime(issue_date, "%Y")
        elif len(issue_date.split("-")) == 2:
            issue_date_dt = datetime.strptime(issue_date, "%Y-%m")
        elif len(issue_date.split("-")) == 3:
            issue_date_dt = datetime.strptime(issue_date, "%Y-%m-%d")

    if pd.isna(row["Publication date (Online)"]):
        online_date_dt = False
    else:
        online_date = clean_string(row["Publication date (Online)"])
        online_date_dt = False

        if len(online_date.split("-")) == 1:
            online_date_dt = datetime.strptime(online_date, "%Y")
        elif len(online_date.split("-")) == 2:
            online_date_dt = datetime.strptime(online_date, "%Y-%m")
        elif len(online_date.split("-")) == 3:
            online_date_dt = datetime.strptime(online_date, "%Y-%m-%d")

    if issue_date_dt and online_date_dt:
        if issue_date_dt < online_date_dt:
            publication_date = issue_date
        else:
            publication_date = online_date
    elif issue_date_dt and not online_date_dt:
        publication_date = issue_date
    elif online_date_dt and not issue_date_dt:
        publication_date = online_date

    return publication_date


def get_license(doi: str):
    license = pd.NA

    if pd.isna(doi):
        return license

    if doi.startswith("https://doi.org/10."):
        # Opportunistically use an email address from the environment to make
        # sure we get better access to the API.
        try:
            request_params = {"mailto": os.environ["EMAIL"]}
        except KeyError:
            request_params = {}

        url = f"https://api.crossref.org/works/{doi}"

        r = requests.get(url, params=request_params)
    else:
        return license

    # HTTP 404 here means the DOI is not registered at Crossref
    if not r.ok:
        return license

    data = r.json()

    # Extract license strings from Crossref in the order we prefer them
    doi_licenses = {}
    try:
        for doi_license in data["message"]["license"]:
            content_version = doi_license["content-version"]
            doi_licenses[content_version] = doi_license["URL"]

        if "am" in doi_licenses:
            license = doi_licenses["am"]
        elif "vor" in doi_licenses:
            license = doi_licenses["vor"]
        elif "tdm" in doi_licenses:
            license = doi_licenses["tdm"]
        else:
            license = doi_licenses["unspecified"]

        # Try to parse various license versions
        if "creativecommons.org" in license:
            if "publicdomain/zero/1.0" in license:
                license = "CC0-1.0"
            elif "publicdomain/mark/1.0" in license:
                license = "CC-PDM-1.0"
            else:
                license = license.replace("/legalcode", "")
                license = license.replace("/deed.en_GB", "")
                license = license.replace("/deed.es", "")
                # Remove trailing slash so we can split on slashes reliably
                license = license.rstrip("/")

                # Special handling for IGO corner case
                if "igo" not in license:
                    # Split on slash and get last two matches from the end
                    license, version = license.split("/")[-2:]
                    # Put it all together
                    license = f"CC-{license}-{version}"
                else:
                    license, version, variation = license.split("/")[-3:]
                    # Put it all together
                    license = f"CC-{license}-{version}-{variation}"

                license = license.upper()
    except KeyError:
        pass

    # Infer copyright for some big publishers. By inspection, this is going to
    # be correct for the majority, but will be incorrect for some corner cases.
    if pd.notna(license):
        license = license.replace(
            "https://www.elsevier.com/tdm/userlicense/1.0/",
            "Copyrighted; all rights reserved",
        )
        license = license.replace(
            "http://www.springer.com/tdm", "Copyrighted; all rights reserved"
        )
        license = license.replace(
            "http://onlinelibrary.wiley.com/termsAndConditions#vor",
            "Copyrighted; all rights reserved",
        )
        license = license.replace(
            "http://www.elsevier.com/open-access/userlicense/1.0/",
            "Copyrighted; all rights reserved",
        )
        license = license.replace(
            "https://www.springer.com/tdm", "Copyrighted; all rights reserved"
        )
        license = license.replace(
            "https://www.springernature.com/gp/researchers/text-and-data-mining",
            "Copyrighted; all rights reserved",
        )
        license = license.replace(
            "https://www.cambridge.org/core/terms", "Copyrighted; all rights reserved"
        )
        license = license.replace(
            "https://academic.oup.com/pages/standard-publication-reuse-rights",
            "Copyrighted; all rights reserved",
        )
        license = license.replace(
            "https://www.elsevier.com/legal/tdmrep-license",
            "Copyrighted; all rights reserved",
        )
        license = license.replace(
            "http://doi.wiley.com/10.1002/tdm_license_1.1",
            "Copyrighted; all rights reserved",
        )

    # Reset some licenses back to pd.NA since we can't determine, and hopefully
    # we can fill in the missing information from repository metadata.
    if pd.notna(license) and "http" in license:
        license = pd.NA

    return license


def get_access_rights(doi: str):
    access_rights = pd.NA

    if pd.isna(doi):
        return access_rights

    if doi.startswith("https://doi.org/10."):
        # Opportunistically use an email address from the environment to make
        # sure we get better access to the API.
        try:
            request_params = {"email": os.environ["EMAIL"]}
        except KeyError:
            request_params = {}

        url = f"https://api.unpaywall.org/v2/{doi}"

        r = requests.get(url, params=request_params)
    else:
        return access_rights

    if not r.ok:
        return access_rights

    data = r.json()

    if data["is_oa"]:
        match data["oa_status"]:
            case "gold":
                access_rights = "Gold Open Access"
            case "green":
                access_rights = "Green Open Access"
            case "hybrid":
                access_rights = "Hybrid Open Access"
            case "bronze":
                access_rights = "Bronze Open Access"
            case _:
                access_rights = "Open Access"
    else:
        access_rights = "Limited Access"

    return access_rights


def add_regions(countries):
    """
    Add regions for a list of countries.
    """
    if pd.isna(countries):
        return pd.NA

    # Don't print "Tibet not found in regex" etc
    coco_logger = coco.logging.getLogger()
    coco_logger.setLevel(logging.CRITICAL)

    # Convert countries to UN regions
    regions = cc.pandas_convert(series=pd.Series(countries.split("; ")), to="UNRegion")

    # Reset log level
    coco_logger.setLevel(logger.level)

    regions = [region for region in regions if region != "not found"]

    return "; ".join(regions)


def add_continents(countries):
    """
    Add continents for a list of countries.
    """
    if pd.isna(countries):
        return pd.NA

    # Don't print "Tibet not found in regex" etc
    coco_logger = coco.logging.getLogger()
    coco_logger.setLevel(logging.CRITICAL)

    # Convert to countries to continents
    continents = cc.pandas_convert(
        series=pd.Series(countries.split("; ")), to="Continent_7"
    )

    # Reset log level
    coco_logger.setLevel(logger.level)

    continents = [continent for continent in continents if continent != "not found"]

    return "; ".join(continents)


def retrieve_abstract_openalex(row: pd.Series) -> str:
    """
    Attempt to retrieve missing abstracts on OpenAlex.
    """
    # If there's already an abstract we can return immediately
    if pd.notna(row["Abstract"]):
        return row["Abstract"]

    # If there is no DOI we can return immediately
    if pd.isna(row["DOI"]):
        return pd.NA

    try:
        pyalex.config.api_key = os.environ["OPENALEX_API_KEY"]
    except KeyError:
        pass

    try:
        w = pyalex.Works()[row["DOI"]]
    except requests.exceptions.HTTPError:
        return pd.NA

    if not w["abstract"]:
        return pd.NA

    return w["abstract"]


def retrieve_publisher_crossref(row: pd.Series) -> str:
    """
    Attempt to retrieve missing publishers from Crossref.
    """
    # If there's already a publisher we can return immediately
    if pd.notna(row["Publisher"]):
        return row["Publisher"]

    # If there is no DOI we can return immediately
    if pd.isna(row["DOI"]):
        return pd.NA

    # Check if the publisher is on Crossref
    try:
        request_params = {"mailto": os.environ["EMAIL"]}
    except KeyError:
        request_params = {}

    url = f"https://api.crossref.org/works/{row['DOI']}"

    r = requests.get(url, params=request_params)

    # HTTP 404 here means the DOI is not registered at Crossref
    if not r.ok:
        return pd.NA

    data = r.json()

    try:
        publisher = data["message"]["publisher"]
    except KeyError:
        return pd.NA

    return publisher


def retrieve_affiliations_openalex(row: pd.Series) -> str:
    """
    Attempt to retrieve missing affiliations from OpenAlex.
    """
    if pd.notna(row["Author affiliations"]):
        return row["Author affiliations"]

    # If there is no DOI we can return immediately
    if pd.isna(row["DOI"]):
        return pd.NA

    try:
        pyalex.config.api_key = os.environ["OPENALEX_API_KEY"]
    except KeyError:
        pass

    try:
        w = pyalex.Works()[row["DOI"]]
    except requests.exceptions.HTTPError:
        return pd.NA

    if not w["authorships"]:
        return pd.NA

    affiliations = list()

    for author in w["authorships"]:
        for affiliation in author["institutions"]:
            affiliation = clean_string(affiliation["display_name"])

            if affiliation not in affiliations:
                affiliations.append(affiliation)

    return "; ".join(affiliations)


def retrieve_funders_openalex(row: pd.Series) -> str:
    """
    Attempt to retrieve missing funders from OpenAlex.
    """
    if pd.notna(row["Funders"]):
        return row["Funders"]

    # If there is no DOI we can return immediately
    if pd.isna(row["DOI"]):
        return pd.NA

    try:
        pyalex.config.api_key = os.environ["OPENALEX_API_KEY"]
    except KeyError:
        pass

    try:
        w = pyalex.Works()[row["DOI"]]
    except requests.exceptions.HTTPError:
        return pd.NA

    if not w["funders"]:
        return pd.NA

    funders = list()

    for funder in w["funders"]:
        funder_cleaned = clean_string(funder["display_name"])

        if funder_cleaned not in funders:
            funders.append(funder_cleaned)

    return "; ".join(funders)


def clean_string(string):
    """
    Clean a string, as I saw some titles and subjects with newlines in them.
    We can't be sure if it is a CR, LF, CRLF, etc, so let's replace both in
    separate passes and then trim the double space if need be.
    """

    if pd.isna(string):
        return pd.NA

    string = string.replace("\n", " ")
    string = string.replace("\r", " ")
    string = string.replace("  ", " ")

    return string.strip()


def normalize_cgiar_affiliations(affiliations: str) -> str:
    """
    Try to normalize affiliations. For now this is only a few cases of acronyms
    and easy replacements for CGIAR centers.
    """
    if pd.isna(affiliations):
        return pd.NA

    affiliations_normalized = list()

    for affiliation in affiliations.split("; "):
        # Naive cleaning of unwanted whitespace
        affiliation = clean_string(affiliation)

        # Strip some nonsense at the beginning and end
        affiliation = affiliation.strip(";.[§¶*†")

        # Strip some acronymns at the end, for example:
        # Nordic Genetic Resources Center (NordGen)
        # Orange Agricultural Institute(Orange)
        affiliation = re.sub(r"\s*\(\w+\)$", "", affiliation)

        # Strip some acronymns at the end, for example:
        # Global Crop Diversity Trust - GCDT
        affiliation = re.sub(r"\s+-\s+[A-Z]+$", "", affiliation)

        affiliation = re.sub(
            r"^Africa Rice Center.+", "Africa Rice Center", affiliation
        )
        affiliation = re.sub(r"^AfricaRice.*", "Africa Rice Center", affiliation)

        # 2026-03-03: Preferred name for the Alliance is to spell both out, as
        # there is no legal "Alliance" entity.
        # See: https://regex101.com/r/DO1sb1/3
        affiliation = re.sub(
            r"^(Alianza|Alliance) (CIAT-|for|of)?\s*Bio(di)?versity\s?(International)?( and)?.*",
            "Bioversity International and International Center for Tropical Agriculture",
            affiliation,
        )
        # Others, similar to above, but careful to not replace previous pattern.
        # See: https://regex101.com/r/qOkswC/2
        affiliation = re.sub(
            r"^Bioversity International (?!and International Center for Tropical Agriculture$).*",
            "Bioversity International and International Center for Tropical Agriculture",
            affiliation,
        )

        affiliation = re.sub(
            r"^Cent(er|re) for International Forestry Research.*",
            "Center for International Forestry Research",
            affiliation,
        )
        affiliation = re.sub(
            r"^CIFOR.*", "Center for International Forestry Research", affiliation
        )

        affiliation = re.sub(
            r"^International Cent(er|re) for Agricultural Research in the Dry Areas.*",
            "International Center for Agricultural Research in the Dry Areas",
            affiliation,
        )
        affiliation = re.sub(
            r"^ICARDA.*",
            "International Center for Agricultural Research in the Dry Areas",
            affiliation,
        )

        affiliation = re.sub(
            r"^International Cent(er|re) for Tropical Agriculture.*",
            "International Center for Tropical Agriculture",
            affiliation,
        )
        affiliation = re.sub(
            r"^Centro Internacional de Agricultura Tropical.*",
            "International Center for Tropical Agriculture",
            affiliation,
        )
        affiliation = re.sub(
            r"^CIAT.*", "International Center for Tropical Agriculture", affiliation
        )

        affiliation = re.sub(
            r"^International Crops Research Institute for the Semi-Arid Tropics.*",
            "International Crops Research Institute for the Semi-Arid Tropics",
            affiliation,
        )
        affiliation = re.sub(
            r"^ICRISAT.*",
            "International Crops Research Institute for the Semi-Arid Tropics",
            affiliation,
        )

        affiliation = re.sub(
            r"^International Food Policy Research Institute.*",
            "International Food Policy Research Institute",
            affiliation,
        )
        affiliation = re.sub(
            r"^IFPRI.*", "International Food Policy Research Institute", affiliation
        )

        affiliation = re.sub(
            r"^International Institute of Tropical Agriculture.*",
            "International Institute of Tropical Agriculture",
            affiliation,
        )
        affiliation = re.sub(
            r"^IITA.*", "International Institute of Tropical Agriculture", affiliation
        )

        affiliation = re.sub(
            r"^International Livestock Research Institute.*",
            "International Livestock Research Institute",
            affiliation,
        )
        affiliation = re.sub(
            r"^International Livestock Research Centre.*",
            "International Livestock Research Institute",
            affiliation,
        )
        affiliation = re.sub(
            r"^ILRI.*", "International Livestock Research Institute", affiliation
        )

        affiliation = re.sub(
            r"^International Maize and Wheat Improvement Cent(er|re).*",
            "International Maize and Wheat Improvement Center",
            affiliation,
        )
        affiliation = re.sub(
            r"^Centro Internacional de Mejoramiento de Ma[ií]z [Yy].*",
            "International Maize and Wheat Improvement Center",
            affiliation,
        )
        affiliation = re.sub(
            r"^CIMMYT.*",
            "International Maize and Wheat Improvement Center",
            affiliation,
        )

        affiliation = re.sub(
            r"^International Potato Cent(er|re).*",
            "International Potato Center",
            affiliation,
        )
        affiliation = re.sub(
            r"^Centro Internacional de la Papa.*",
            "International Potato Center",
            affiliation,
        )
        affiliation = re.sub(r"^CIP.*", "International Potato Center", affiliation)

        affiliation = re.sub(
            r"^International Rice Research Institute.*",
            "International Rice Research Institute",
            affiliation,
        )
        affiliation = re.sub(
            r"^IRRI.*", "International Rice Research Institute", affiliation
        )

        affiliation = re.sub(
            r"^International Water Management Institute.*",
            "International Water Management Institute",
            affiliation,
        )
        affiliation = re.sub(
            r"^IWMI.*", "International Water Management Institute", affiliation
        )

        affiliation = re.sub(
            r"^World Agroforestry Cent(er|re)\s?.*", "World Agroforestry", affiliation
        )
        affiliation = re.sub(
            r"^International Cent(er|re) for Research in Agroforestry.*",
            "World Agroforestry",
            affiliation,
        )
        affiliation = re.sub(r"^ICRAF.*", "World Agroforestry", affiliation)

        affiliation = re.sub(r"^WorldFish.*", "WorldFish", affiliation)

        # Big normalization on CGIAR Research Programs because they cover over 10
        # years of CGIAR outputs. Start by normalizing all prefixes, then align
        # to the list of CRPs. Also, tell Black to not format this so it's easier
        # to read.
        # fmt: off
        affiliation = re.sub(r"^(CRP|CGIAR\s+Research\s+Programs?)\s+((on|-)\s+)?","CGIAR Research Program on ", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Agriculture for Nutrition and Health.*","CGIAR Research Program on Agriculture for Nutrition and Health", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Aquatic Agricultural Systems.*","CGIAR Research Program on Aquatic Agricultural Systems", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CC?GIAR Research Program(me)? on Climate Change, Agriculture(,)? and Food Security.*","CGIAR Research Program on Climate Change, Agriculture and Food Security", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^The CGIAR Research Program on Climate Change Agriculture and Food Security.*","CGIAR Research Program on Climate Change, Agriculture and Food Security", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Dryland Cereals.*","CGIAR Research Program on Dryland Cereals", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Dryland Systems.*","CGIAR Research Program on Dryland Systems", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Excellence in Breeding.*","CGIAR Research Program on Excellence in Breeding", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Fish.*","CGIAR Research Program on Fish", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Forests, Trees and Agroforestry.*","CGIAR Research Program on Forests, Trees and Agroforestry", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Grain Legumes (?!and Dryland Cereals$).*","CGIAR Research Program on Grain Legumes", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Grain Legumes and Dryland Cereals.*","CGIAR Research Program on Grain Legumes and Dryland Cereals", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Integrated Systems for the Humid Tropics.*","CGIAR Research Program on Integrated Systems for the Humid Tropics", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Livestock (?!and Fish$).*","CGIAR Research Program on Livestock", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Livestock and Fish.*","CGIAR Research Program on Livestock and Fish", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Maize.*","CGIAR Research Program on Maize", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Polic(ies|y), Institutions,? and Markets?.*","CGIAR Research Program on Policies, Institutions, and Markets", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Rice.*","CGIAR Research Program on Rice", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Roots, Tubers and Bananas.*","CGIAR Research Program on Roots, Tubers and Bananas", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Water, Land and Ecosystems.*","CGIAR Research Program on Water, Land and Ecosystems", affiliation, flags=re.IGNORECASE)
        affiliation = re.sub(r"^CGIAR Research Program on Wheat.*","CGIAR Research Program on Wheat", affiliation, flags=re.IGNORECASE)
        # fmt: on

        if affiliation not in affiliations_normalized:
            affiliations_normalized.append(affiliation)

    return "; ".join(affiliations_normalized)
