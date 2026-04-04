#!/usr/bin/env python3

# icrisat_json_to_csv.py v0.0.7
#
# Copyright Alan Orth.
#
# SPDX-License-Identifier: GPL-3.0-only
#
# ---
#
# Helper script to parse the JSON file exported from ICRISAT EPrints.
#
# Tested on Python 3.13.

import csv
import json
import logging

from util import clean_string, normalize_doi

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logging.basicConfig(format="%(message)s")


def export_row(row):
    try:
        title = clean_string(row["title"])
    except KeyError:
        title = None

    authors = list()
    try:
        for author in row["creators"]:
            # The family or given name for this author may be blank
            try:
                family_name = author["name"]["family"]
                given_name = author["name"]["given"]
                author_name = f"{family_name}, {given_name}"

                if author_name not in authors:
                    authors.append(author_name)
            except KeyError:
                continue
    except KeyError:
        authors = list()

    affiliations = list()
    try:
        for affiliation in row["affiliation"]:
            if affiliation not in affiliations:
                affiliations.append(affiliation)
    except KeyError:
        affiliations = ""

    funders = list()
    try:
        for funder in row["funders"]:
            if funder not in funders:
                funders.append(funder)
    except KeyError:
        funders = ""

    try:
        abstract = row["abstract"]
    except KeyError:
        abstract = None

    try:
        # Make sure this is something like a DOI or a URL...
        if "http" in row["id_number"] or "10." in row["id_number"]:
            doi = normalize_doi(row["id_number"])
        else:
            doi = None
    except (KeyError, TypeError):
        doi = None

    # Try to capture the official_url as the DOI if we don't have a DOI already.
    # We have to try/except here because not all items have official_url.
    try:
        if not doi and len(row["official_url"]) > 0:
            doi = normalize_doi(row["official_url"])
    except KeyError:
        pass

    # Repository URI
    try:
        uri = row["uri"]
    except KeyError:
        uri = None

    try:
        date = row["date"]
    except KeyError:
        date = None

    try:
        publication = row["publication"]
    except KeyError:
        publication = None

    try:
        issn = row["issn"]
    except KeyError:
        issn = None

    try:
        isbn = row["isbn"]
    except KeyError:
        isbn = None

    try:
        publisher = row["publisher"]
    except KeyError:
        publisher = None

    try:
        volume = row["volume"]
    except KeyError:
        volume = None

    try:
        issue = row["number"]
    except KeyError:
        issue = None

    # From what I've seen, EPrints includes the license at the document level for
    # items with PDFs. This doesn't check for multiple PDFs, and I've only tried
    # to match the license types I saw in my sample.
    try:
        for document in row["documents"]:
            if document["mime_type"] == "application/pdf":
                match document["license"]:
                    case "cc_by":
                        license = "CC-BY"
                    case "cc_attribution":
                        license = "CC-BY"
                    case "cc_by_nc":
                        license = "CC-BY-NC"
                    case "cc_by_sa":
                        license = "CC-BY-SA"
                    case "cc_by_nc_nd":
                        license = "CC-BY-NC-ND"
                    case _:
                        logger.info(f"Unmatched license: {row['license']}")
                        license = None
    except KeyError:
        license = None

    try:
        # From a large sample it seems there are three possible values?
        match row["full_text_status"]:
            case "public":
                access_rights = "Open Access"
            case "restricted":
                access_rights = "Limited Access"
            case "none":
                access_rights = "Limited Access"
            case _:
                access_rights = None
    except KeyError:
        access_rights = None

    # Extract uncontrolled keywords as subjects for now. In EPrints they are
    # apparently one long string, and I see a lot of "\r\n" and whitespace in
    # them, so we need to split and clean them.
    subjects = list()
    try:
        # Oh my gosh, there are keyword strings separating multiple values with
        # semi-colons!
        row["keywords"] = row["keywords"].replace(";", ",")

        for subject in row["keywords"].lower().split(","):
            if clean_string(subject) not in subjects:
                subjects.append(clean_string(subject))
    except KeyError:
        # Use an empty list here so we can append later
        subjects = list()

    try:
        extent = row["pagerange"]
    except KeyError:
        extent = ""

    try:
        countries = row["country"]
    except KeyError:
        countries = ""

    # In EPrints the language is apparently related to the document
    try:
        language = row["documents"][0]["language"]
    except KeyError:
        language = ""

    try:
        item_type = row["type"]

        # Override EPrints catch-all "Monograph" type using the subtype.
        if item_type == "monograph":
            match row["monograph_type"]:
                case "discussion_paper":
                    item_type = "Working Paper"
                case "manual":
                    item_type = "Manual"
                case "project_report":
                    item_type = "Report"
                case "research_report":
                    item_type = "Report"
                case "technical_report":
                    item_type = "Report"
                case "working_paper":
                    item_type = "Working Paper"
                case _:
                    item_type = "Other"
    except KeyError:
        item_type = ""

    # ICRISAT's repository has some controlled subjects that use codes. If
    # we see these, we should add them to the subjects.
    try:
        if "s26" in row["subjects"] and "food security" not in subjects:
            subjects.append("food security")

        if "s2.17" in row["subjects"] and "food and nutrition" not in subjects:
            subjects.append("food and nutrition")
    except KeyError:
        pass

    writer.writerow(
        {
            "Title": title,
            "Authors": "; ".join(authors),
            "Author affiliations": "; ".join(affiliations),
            "Abstract": abstract,
            "DOI": doi,
            "Repository link": uri,
            "Publication date": date,
            "Journal": publication,
            "ISSN": issn,
            "ISBN": isbn,
            "Publisher": publisher,
            "Volume": volume,
            "Issue": issue,
            "Subjects": "; ".join(subjects),
            "Funders": "; ".join(funders),
            "Pages": extent,
            "Countries": "; ".join(countries),
            "Language": language,
            "Access rights": access_rights,
            "Usage rights": license,
            "Type": item_type,
        }
    )


input_file = "data/raw/icrisat.json"
output_file = "data/raw/icrisat.csv"

with open(input_file, "r") as f:
    icrisat_json = json.load(f)
    logger.info(f"Opened {input_file}")

# Open the output file and keep it open so we can use the CSV writer in
# the export_row function
output_file_handle = open(output_file, "w")

fieldnames = [
    "Title",
    "Authors",
    "Author affiliations",
    "Abstract",
    "DOI",
    "Repository link",
    "Publication date",
    "Journal",
    "ISSN",
    "ISBN",
    "Publisher",
    "Volume",
    "Issue",
    "Subjects",
    "Funders",
    "Pages",
    "Countries",
    "Language",
    "Access rights",
    "Usage rights",
    "Type",
]
writer = csv.DictWriter(output_file_handle, fieldnames=fieldnames)
writer.writeheader()
logger.info(f"Writing to {output_file}")

for row in icrisat_json:
    export_row(row)

output_file_handle.close()
