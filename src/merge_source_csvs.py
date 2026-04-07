#!/usr/bin/env python3
#
# merge_source_csvs.py v0.0.1
#
# SPDX-License-Identifier: GPL-3.0-only
#

import logging

import pandas as pd

import util

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logging.basicConfig(format="%(message)s")

# Read all source CSVs into data frames. Use categorical dtype for some fields
# that have a limited number of values. Use the pyarrow dtype backend because
# pyarrow dtypes use significantly less memory than pandas default dtypes.
df_cgspace = pd.read_csv(
    "data/raw/cgspace.csv",
    dtype={
        "dcterms.accessRights": "category",
        "dcterms.language": "category",
        "dcterms.license": "category",
        "dcterms.type": "category",
        "dcterms.issued": "string[pyarrow]",  # Force dates to be strings
        "dcterms.available": "string[pyarrow]",  # Force dates to be strings
    },
    dtype_backend="pyarrow",
)

# Rename columns to be more human readable
df_cgspace = df_cgspace.rename(
    columns={
        "dc.title": "Title",
        "dc.contributor.author": "Authors",
        "cg.contributor.affiliation": "Author affiliations",
        "dcterms.abstract": "Abstract",
        "cg.contributor.donor": "Funders",
        "cg.identifier.doi": "DOI",
        "dcterms.issued": "Publication date",
        "dcterms.available": "Publication date (Online)",
        "dcterms.language": "Language",
        "cg.journal": "Journal",
        "cg.issn": "ISSN",
        "cg.isbn": "ISBN",
        "cg.volume": "Volume",
        "cg.issue": "Issue",
        "dcterms.extent": "Pages",
        "dcterms.publisher": "Publisher",
        "dcterms.subject": "Keywords",
        "cg.coverage.country": "Countries",
        "dcterms.accessRights": "Access rights",
        "dcterms.license": "Usage rights",
        "dcterms.type": "Type",
        "dc.identifier.uri": "Repository link",
    }
)

# Rename some MEL types on CGSpace
df_cgspace["Type"] = df_cgspace["Type"].str.replace(
    r"^Other \([Tt]hesis\)$", "Thesis", regex=True
)
# Normalize some non-CG Core types
df_cgspace["Type"] = df_cgspace["Type"].str.replace(
    "Conference Paper Abstract", "Abstract"
)

# Rename some multi-value types on CGSpace to use the primary type:
#   - https://hdl.handle.net/10568/115237
#   - https://hdl.handle.net/10568/115546
# Note: these have been fixed on the repository but adding overrides here so we
# don't have to re-harvest our dataset.
df_cgspace["Type"] = df_cgspace["Type"].str.replace(
    "Conference Paper; Poster", "Conference Paper"
)
df_cgspace["Type"] = df_cgspace["Type"].str.replace(
    "Poster; Conference Paper", "Conference Paper"
)

# Drop "Other" license because it adds nothing of value.
df_cgspace["Usage rights"] = df_cgspace["Usage rights"].replace("Other", pd.NA)

df_melspace = pd.read_csv(
    "data/raw/melspace.csv",
    dtype={
        "dc.identifier.status": "category",
        "dc.language": "category",
        "dc.rights": "category",
        "dc.type": "category",
        "dcterms.issued": "string[pyarrow]",
        "dcterms.available": "string[pyarrow]",
    },
    dtype_backend="pyarrow",
)

# Concatenate authors. MELSpace uses dc.creator as the first author, and
# dc.contributor for the other authors. This is not very clever, but I can't
# figure out how to deal with missing data, so I fill it with a placeholder
# text I can replace.
df_melspace["Authors"] = (
    df_melspace["dc.creator"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(df_melspace["dc.contributor"].fillna("MISSING DATA").astype(str), sep="; ")
)

# Replace MISSING DATA
# See: https://regex101.com/r/JeGDid/1
df_melspace["Authors"] = df_melspace["Authors"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

df_melspace["Keywords"] = (
    df_melspace["cg.subject.agrovoc"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(df_melspace["dc.subject"].fillna("MISSING DATA").astype(str), sep="; ")
)

df_melspace["Keywords"] = df_melspace["Keywords"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

df_melspace = df_melspace.rename(
    columns={
        "dc.title": "Title",
        "cg.contributor.center": "Author affiliations",
        "dc.description.abstract": "Abstract",
        "cg.contributor.funder": "Funders",
        "cg.identifier.doi": "DOI",
        "dcterms.issued": "Publication date",
        "dcterms.available": "Publication date (Online)",
        "dc.language": "Language",
        "cg.journal": "Journal",
        "cg.issn": "ISSN",
        "cg.isbn": "ISBN",
        "cg.volume": "Volume",
        "cg.issue": "Issue",
        "dcterms.extent": "Pages",
        "dc.publisher": "Publisher",
        "cg.coverage.country": "Countries",
        "dc.identifier.status": "Access rights",
        "dc.rights": "Usage rights",
        "dc.type": "Type",
        "dc.identifier.uri": "Repository link",
    }
)

df_worldfish = pd.read_csv(
    "data/raw/worldfish.csv",
    dtype={
        "cg.identifier.status": "category",
        "dc.language": "category",
        "dc.rights": "category",
        "dc.type": "category",
        "dc.date.issued": "string[pyarrow]",
    },
    dtype_backend="pyarrow",
)

df_worldfish["Keywords"] = (
    df_worldfish["dc.subject"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(
        df_worldfish["cg.subject.agrovoc"].fillna("MISSING DATA").astype(str), sep="; "
    )
)

df_worldfish["Keywords"] = df_worldfish["Keywords"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

df_worldfish = df_worldfish.rename(
    columns={
        "dc.title": "Title",
        "dc.creator": "Authors",
        "cg.contributor.affiliation": "Author affiliations",
        "dc.description.abstract": "Abstract",
        "cg.contributor.funder": "Funders",
        "dc.identifier.doi": "DOI",
        "dc.date.issued": "Publication date",
        "dc.language": "Language",
        "dc.source": "Journal",
        "dc.identifier.issn": "ISSN",
        "dc.identifier.isbn": "ISBN",
        "dc.publisher": "Publisher",
        "cg.coverage.country": "Countries",
        "cg.identifier.status": "Access rights",
        "dc.rights": "Usage rights",
        "dc.type": "Type",
        "dc.identifier.uri": "Repository link",
    }
)

# Rename some MEL types on WorldFish
df_worldfish["Type"] = df_worldfish["Type"].str.replace(
    r"^Other \([Tt]hesis\)$", "Thesis", regex=True
)

# Clean up WorldFish's combined journal format.
# See: https://regex101.com/r/BleYKS/1
df_worldfish["Journal"] = df_worldfish["Journal"].str.replace(r";.*$", "", regex=True)

# Manual replacement of author name to fix encoding issue
df_worldfish["Authors"] = df_worldfish["Authors"].str.replace(
    "Evensen, Ã.", "Evensen, Ø."
)

df_cifor = pd.read_csv(
    "data/raw/cifor.csv",
    dtype={
        "dc.language.iso": "category",
        "dc.rights.uri": "category",
        "dc.type": "category",
        "dcterms.issued": "string[pyarrow]",
        "dcterms.available": "string[pyarrow]",
    },
    dtype_backend="pyarrow",
)

df_cifor["Keywords"] = (
    df_cifor["dc.subject"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(df_cifor["cg.subject.cifor"].fillna("MISSING DATA").astype(str), sep="; ")
)

df_cifor["Keywords"] = df_cifor["Keywords"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

# Concatenate affiliations
df_cifor["Author affiliations"] = (
    df_cifor["cg.contributor.affiliation"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(
        df_cifor["cg.contributor.center"].fillna("MISSING DATA").astype(str), sep="; "
    )
)

df_cifor["Author affiliations"] = df_cifor["Author affiliations"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

df_cifor = df_cifor.rename(
    columns={
        "dc.title": "Title",
        "dc.contributor.author": "Authors",
        "dc.description.abstract": "Abstract",
        "cg.contributor.donor": "Funders",
        "dc.identifier.doi": "DOI",
        "dcterms.issued": "Publication date",
        "dcterms.available": "Publication date (Online)",
        "dc.language.iso": "Language",
        "dc.source.title": "Journal",
        "dc.identifier.issn": "ISSN",
        "dc.identifier.isbn": "ISBN",
        "dc.source.volume": "Volume",
        "dc.publisher.name": "Publisher",
        "cg.coverage.country": "Countries",
        "dc.rights.uri": "Usage rights",
        "dc.type": "Type",
        "dc.identifier.uri": "Repository link",
    }
)

# Fix CIFOR handle links
df_cifor["Repository link"] = df_cifor["Repository link"].str.replace(
    "#/", "https://data.cifor-icraf.org/dspace/handle/"
)

df_cimmyt = pd.read_csv(
    "data/raw/cimmyt.csv",
    dtype={
        "dc.rights.accesslevel": "category",
        "dc.type": "category",
        "dc.date.issued": "string[pyarrow]",
    },
    dtype_backend="pyarrow",
)

# CIMMYT uses three fields for abstracts so we need to concatenate them in order
# of prevalence in their repository.
#   - dc.description.abstract: 3000
#   - dc.description: 2800
#   - dcterms.description: 1500
df_cimmyt["Abstract"] = (
    df_cimmyt["dc.description.abstract"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(df_cimmyt["dc.description"].fillna("MISSING DATA").astype(str))
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(df_cimmyt["dcterms.description"].fillna("MISSING DATA").astype(str))
)

df_cimmyt["Abstract"] = df_cimmyt["Abstract"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

df_cimmyt["Keywords"] = (
    df_cimmyt["dc.subject.agrovoc"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(df_cimmyt["dc.subject.other"].fillna("MISSING DATA").astype(str), sep="; ")
)

df_cimmyt["Keywords"] = df_cimmyt["Keywords"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

df_cimmyt["Language"] = (
    df_cimmyt["dc.language"]
    .fillna("MISSING DATA")
    .astype(str)
    .str.cat(df_cimmyt["dcterms.language"].fillna("MISSING DATA").astype(str), sep="; ")
)

df_cimmyt["Language"] = df_cimmyt["Language"].str.replace(
    r"((;\s)?MISSING DATA(;\s)?)", "", regex=True
)

df_cimmyt = df_cimmyt.rename(
    columns={
        "dc.title": "Title",
        "dc.creator": "Authors",
        "dc.creator.corporate": "Author affiliations",
        "dc.relation.funderName": "Funders",
        "dc.identifier.doi": "DOI",
        "dc.date.issued": "Publication date",
        "dc.source.journal": "Journal",
        "dc.source.issn": "ISSN",
        "dc.source.isbn": "ISBN",
        "dc.source.volume": "Volume",
        "dc.source.issue": "Issue",
        "dc.description.pages": "Pages",
        "dc.publisher": "Publisher",
        "dc.coverage.countryfocus": "Countries",
        "dc.type": "Type",
        "dc.identifier.uri": "Repository link",
    }
)

df_cimmyt["Type"] = df_cimmyt["Type"].str.replace(
    r"^Article$", "Journal Article", regex=True
)

# CIMMYT uses values like "8; art. 138" for some issues, which do not seem to be
# accurate. I will drop them...
df_cimmyt["Issue"] = df_cimmyt["Issue"].str.replace(r"^\d+;.+$", "", regex=True)
# CIMMYT puts the article number here, for example "art. 11701" or "Art253"
df_cimmyt["Issue"] = df_cimmyt["Issue"].str.replace(r"^[Aa]rt.*$", "", regex=True)

df_icrisat = pd.read_csv(
    "data/raw/icrisat-filtered.csv",
    dtype={
        "Access rights": "category",
        "Publication date": "string[pyarrow]",
        "Type": "category",
        "Usage rights": "category",
    },
    dtype_backend="pyarrow",
)

# Rename to match other sources
df_icrisat = df_icrisat.rename(
    columns={
        "Subjects": "Keywords",
    }
)

# Rename ICRISAT types to match other sources
df_icrisat["Type"] = df_icrisat["Type"].str.replace(
    r"^article$", "Journal Article", regex=True
)
df_icrisat["Type"] = df_icrisat["Type"].str.replace(r"^book$", "Book", regex=True)
df_icrisat["Type"] = df_icrisat["Type"].str.replace(
    r"^book_section$", "Book Chapter", regex=True
)
df_icrisat["Type"] = df_icrisat["Type"].str.replace(
    r"^conference_item$", "Conference Paper", regex=True
)
df_icrisat["Type"] = df_icrisat["Type"].str.replace(r"^thesis$", "Thesis", regex=True)

# Add source column
df_cgspace["Source"] = "CGSpace DSpace"
df_melspace["Source"] = "MELSpace DSpace"
df_worldfish["Source"] = "WorldFish DSpace"
df_cifor["Source"] = "CIFOR DSpace"
df_cimmyt["Source"] = "CIMMYT DSpace"
df_icrisat["Source"] = "ICRISAT OAR"

logger.info("Merging sources...")
logger.info(f"> CGSpace: {df_cgspace.shape[0]} records")
logger.info(f"> MELSpace: {df_melspace.shape[0]} records")
logger.info(f"> WorldFish: {df_worldfish.shape[0]} records")
logger.info(f"> CIFOR: {df_cifor.shape[0]} records")
logger.info(f"> CIMMYT: {df_cimmyt.shape[0]} records")
logger.info(f"> ICRISAT: {df_icrisat.shape[0]} records\n")

# Concatenate the data frames
# See: https://stackoverflow.com/a/48052579
df_final = pd.concat(
    [
        df_cgspace,
        df_melspace,
        df_worldfish,
        df_cifor,
        df_cimmyt,
        df_icrisat,
    ],
    join="outer",
)

# I think this technically saves memory. I see a ~60MB difference in mprof so I
# guess it is worth it.
del df_cgspace, df_melspace, df_worldfish, df_cifor, df_cimmyt, df_icrisat

# Check how many rows we have total before removing any records
total_number_records = df_final.shape[0]

logger.info(f"Starting with {total_number_records} records...")
df_final.to_csv("data/out/all.csv", index=False)
logger.info(f"> Wrote {total_number_records} records to data/out/all.csv\n")

# Normalize DOIs so we can deduplicate them.
df_final["DOI"] = df_final["DOI"].apply(util.normalize_doi)
# Manually strip ";" from the end of DOIs since they are valid characters in DOIs
# but in this case will have been a result of splitting on multiple DOIs above.
df_final["DOI"] = df_final["DOI"].str.replace(r";$", "", regex=True)
# I don't love this, but we need to replace all text values that are not DOIs
# after attempting to normalize them above because in this dataset a DOI should
# be a DOI, not just a URL.
df_final.loc[~df_final["DOI"].str.contains("https://doi.org/10."), "DOI"] = pd.NA

# Determine the publication date by getting the earlier of the issue date and
# the online date. The `axis=1` means we want to apply this function on each
# row instead of each column, so we can compare the item's dates.
df_final["Publication date"] = df_final.apply(util.get_publication_date, axis=1)

# Truncate dates to YYYY and save to new Year column
df_final["Year"] = df_final["Publication date"].str.slice(start=0, stop=4)

logger.info("Removing duplicates...")

# Note to future self: use a bitwise AND to select rows where a DOI is duplicated
# and the DOI is not NA, because we don't want to count NAs as duplicate.
df_duplicates = df_final[df_final["DOI"].duplicated() & df_final["DOI"].notna()]
duplicate_doi_count = df_duplicates.shape[0]
# Note: we will write more duplicates to the file in append mode later
df_duplicates.to_csv("data/out/duplicates.csv", index=False)

# Remove duplicates using the DOI as the unique identifier (skipping blanks)
df_final = df_final[~df_final["DOI"].duplicated() | df_final["DOI"].isna()]

logger.info(f"> Removed {duplicate_doi_count} duplicate DOIs")

# Collapse whitespace in preparation for title normalization and deduplication
df_final["Title"] = (
    df_final["Title"].str.strip().str.replace(r"\s{2,}", " ", regex=True)
)

# Remove duplicates using the title and type as a key. DOIs are a better unique
# identifier, but sometimes there are typos or case differences. Also, by using
# both the title and the item type, we handle the case of false positives where
# the same title is used by a journal article and a working paper, etc. For now
# this seems to be enough, but certain datasets may have null types or titles
# that will need some special handling. Here we also strip trailing periods at
# the end of the line because there are many occurrences of unnecessary periods
# in titles, though some are legitimate, for example scientific names:
#
# > Gambart, C., Vanluchene, M., Swennen, R. and Carpentier, S. (2023). Exploring nitrogen use efficiency in Musa spp. Acta Hortic. 1367, 141-150 DOI: 10.17660/ActaHortic.2023.1367.16
df_final["Title Normalized"] = (
    df_final["Title"].str.rstrip('.').str.cat(df_final["Type"]).str.strip().str.lower()
)
# Get duplicate rows according to the title + type key in our temporary column,
# then drop it before writing so we don't have mismatched columns in the output.
df_duplicates = df_final[df_final["Title Normalized"].duplicated()].drop(
    "Title Normalized", axis="columns"
)
duplicate_title_count = df_duplicates.shape[0]
# Now we append the duplicate records to the same file without the header
df_duplicates.to_csv("data/out/duplicates.csv", mode="a", header=False, index=False)

df_final = df_final.drop_duplicates(subset=["Title Normalized"], keep="first")
df_final = df_final.drop("Title Normalized", axis="columns")

logger.info(f"> Removed {duplicate_title_count} duplicate titles")
logger.info(
    f"> Wrote {duplicate_doi_count + duplicate_title_count} records to data/out/duplicates.csv\n"
)

del df_duplicates

# "Problematic" for lack of a better descriptor
logger.info("Removing problematic records...")

# Remove rows with titles containing "Annual Report". For this dataset there are
# no false positives, but for others we should be more careful (matching along
# with type for example).
df_removed = df_final[df_final["Title"].str.contains("Annual Report", case=False)]
annual_report_count = df_removed.shape[0]
df_removed.to_csv("data/out/removed.csv", index=False)
df_final = df_final[~df_final["Title"].str.contains("Annual Report", case=False)]
logger.info(f"> Removed {annual_report_count} annual reports")

# Filter DOIs and other URLs by our `data/uris-to-remove.csv` list.
df_uris_to_remove = pd.read_csv("data/uris-to-remove.csv")
df_removed = df_final[
    df_final["DOI"].isin(df_uris_to_remove["uri"])
    | df_final["Repository link"].isin(df_uris_to_remove["uri"])
]
df_removed.to_csv("data/out/removed.csv", mode="a", header=False, index=False)
removed_uris_count = df_removed.shape[0]
df_final = df_final[~df_final["DOI"].isin(df_uris_to_remove["uri"])]
df_final = df_final[~df_final["Repository link"].isin(df_uris_to_remove["uri"])]
logger.info(
    f"> Removed {removed_uris_count} problematic URIs (out of {df_uris_to_remove.shape[0]} considered)"
)
logger.info(
    f"> Wrote {annual_report_count + removed_uris_count} records to data/out/removed.csv\n"
)

del df_removed

logger.info(f"Processing remaining {df_final.shape[0]} records...")

# Write all DOIs to text for debugging
df_final[df_final["DOI"].notna()]["DOI"].to_csv("data/out/dois.txt", header=False, index=False)
logger.info(f"> Wrote {df_final[df_final["DOI"].notna()]["DOI"].shape[0]} DOIs to data/out/dois.txt")

# 2026-03-04: we agreed to normalize all report types to "Report".
df_final["Type"] = df_final["Type"].str.replace(r"^.+ Report$", "Report", regex=True)

###
# Normalize subjects
###

# Replace "spectroscopy;" → "spectroscopy"
df_final["Keywords"] = df_final["Keywords"].str.replace(r";\s?$", "", regex=True)

# Lower all subjects
df_final["Keywords"] = df_final["Keywords"].str.lower()

# Deduplicate subjects since we've merged various keyword and subject fields
df_final["Keywords"] = df_final["Keywords"].apply(util.deduplicate_subjects)

# Normalize languages (mostly to fix CIMMYT data)
df_final["Language"] = df_final["Language"].apply(util.deduplicate_subjects)
df_final["Language"] = df_final["Language"].str.replace("English (United States)", "en")
df_final["Language"] = df_final["Language"].str.replace(r"^English$", "en", regex=True)
df_final["Language"] = df_final["Language"].str.replace("English", "en")
df_final["Language"] = df_final["Language"].str.replace("Spanish", "es")
df_final["Language"] = df_final["Language"].str.replace("Russian", "ru")
df_final["Language"] = df_final["Language"].str.replace("zho", "zh")

# Apply clean string to reduce whitespace before normalizing
df_final["Journal"] = df_final["Journal"].apply(util.clean_string)
# Strip some acronymns at the end of journal articles to help normalize them
df_final["Journal"] = df_final["Journal"].str.replace(r"\s*\(\w+\)$", "", regex=True)
# Strip a comma at the end of the string, which I saw in some cases
df_final["Journal"] = df_final["Journal"].str.replace(r",$", "", regex=True)
# Normalize some journals... a bit manual ugh.
df_final["Journal"] = df_final["Journal"].str.replace("Journal Of", "Journal of")
df_final["Journal"] = df_final["Journal"].str.replace(
    r"^(PLoS One|PLoS ONE|PLOS ONE)$", "PLOS One", regex=True
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Pacific conservation Biology", "Pacific Conservation Biology"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "African Journal of Food Agriculture, Nutrition and Development",
    "African Journal of Food, Agriculture, Nutrition and Development",
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Environmental research letters", "Environmental Research Letters"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Agricultural systems", "Agricultural Systems"
)
df_final["Journal"] = df_final["Journal"].str.replace("Soil systems", "Soil Systems")
df_final["Journal"] = df_final["Journal"].str.replace(
    "in silico Plants", "In Silico Plants"
)
df_final["Journal"] = df_final["Journal"].str.replace("WATER", "Water")
df_final["Journal"] = df_final["Journal"].str.replace(
    "Outlook On Agriculture", "Outlook on Agriculture"
)
df_final["Journal"] = df_final["Journal"].str.replace("Sage Open", "SAGE Open")
df_final["Journal"] = df_final["Journal"].str.replace(
    "Acta agriculturae Slovenica", "Acta Agriculturae Slovenica"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "People Plants Planet", "Plants, People, Planet"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Plants People Planet", "Plants, People, Planet"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Revista Latinoamericana De La Papa", "Revista Latinoamericana de la Papa"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Trees Forests and People", "Trees, Forests and People"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Legume Research- An International Journal",
    "Legume Research - An International Journal",
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "PLOS Neglected Tropical Diseases", "PLoS Neglected Tropical Diseases"
)
df_final["Journal"] = df_final["Journal"].str.replace("SOIL", "Soil")
df_final["Journal"] = df_final["Journal"].str.replace("AMBIO", "Ambio")
df_final["Journal"] = df_final["Journal"].str.replace(
    "Science of the Total Environment", "Science of The Total Environment"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Acta Agriculturae Scandinavica, Section B - Soil & Plant Science",
    "Acta Agriculturae Scandinavica, Section B — Soil & Plant Science",
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Genetics Selection Evolution", "Genetics, Selection, Evolution"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "JOURNAL OF ANIMAL SCIENCE", "Journal of Animal Science"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "ELECTRONIC JOURNAL OF PLANT BREEDING", "Electronic Journal of Plant Breeding"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Journal of hydrology: regional studies", "Journal of Hydrology: Regional Studies"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "Tropical Grasslands-Forrajes Tropicales",
    "Tropical Grasslands - Forrajes Tropicales",
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "World’s Veterinary Journal", "World's Veterinary Journal"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "G3: Genes | Genomes | Genetics (G3)", "G3: Genes, Genomes, Genetics"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "LWT-Food Science and Technology", "LWT - Food Science and Technology"
)
df_final["Journal"] = df_final["Journal"].str.replace(
    "CyTA-Journal of Food", "CyTA - Journal of Food"
)
df_final["Journal"] = df_final["Journal"].str.replace("F1000 Research", "F1000Research")

# Normalize any Unicode dashes other than "-" in the ISSN
df_final["ISSN"] = df_final["ISSN"].str.replace(r"(–|—)", "-", regex=True)
# Strip whitespace in ISSNs
df_final["ISSN"] = df_final["ISSN"].str.replace(r"\s+-\s+", "-", regex=True)
# Strip some unnecessary extra data in ISSNs
df_final["ISSN"] = df_final["ISSN"].str.replace(" (Online)", "")
# Make sure the string at least *starts* with something like an ISSN. To do this
# more robustly we'd have to handle multi-value fields separated by "; " but oh
# well.
df_final.loc[
    ~df_final["ISSN"].str.contains(r"^[0-9]{4}-[0-9]{3}[0-9X]", regex=True), "ISSN"
] = ""


logger.info("> Looking up licenses on Crossref...")
# Get licenses from Crossref because it's more reliable and standardized
df_final["Crossref"] = df_final["DOI"].apply(util.get_license)
# Fill in missing licenses from repository metadata
df_final["Usage rights"] = df_final["Crossref"].combine_first(df_final["Usage rights"])
df_final = df_final.drop("Crossref", axis="columns")
# Minor alignments for CIFOR licenses
df_final["Usage rights"] = df_final["Usage rights"].str.replace(
    r"^.+\/by\/4\.0.*$", "CC-BY-4.0", regex=True
)
df_final["Usage rights"] = df_final["Usage rights"].str.replace(
    r"^.+\/by-nc-nd\/4\.0.*$", "CC-BY-NC-ND-4.0", regex=True
)
# Minor alignment for WorldFish licenses
df_final["Usage rights"] = df_final["Usage rights"].str.replace(
    "CC BY 4.0", "CC-BY-4.0"
)

logger.info("> Looking up access rights on Unpaywall...")
# Get access rights from Unpaywall because it's more reliable and standardized
df_final["Unpaywall"] = df_final["DOI"].apply(util.get_access_rights)
# Fill in missing access rights from repository metadata
df_final["Access rights"] = df_final["Unpaywall"].combine_first(
    df_final["Access rights"]
)
df_final = df_final.drop("Unpaywall", axis="columns")
# Minor alignment for CIFOR and MELSpace access rights
df_final["Access rights"] = df_final["Access rights"].str.replace(
    "Closed access", "Limited Access"
)
df_final["Access rights"] = df_final["Access rights"].str.replace(
    "Gold open access", "Gold Open Access"
)
df_final["Access rights"] = df_final["Access rights"].str.replace(
    "Open access", "Open Access"
)
# Minor alignment of MEL access rights
df_final["Access rights"] = df_final["Access rights"].str.replace(
    "Limited access", "Limited Access"
)
df_final["Access rights"] = df_final["Access rights"].str.replace(
    "Timeless limited access", "Limited Access"
)

# Retrieve missing abstracts from OpenAlex
logger.info("> Retrieving missing abstracts from OpenAlex...")
df_final["Abstract"] = df_final.apply(util.retrieve_abstract_openalex, axis=1)

# Retrieve missing publishers from Crossref
logger.info("> Retrieving missing publishers from Crossref...")
df_final["Publisher"] = df_final.apply(util.retrieve_publisher_crossref, axis=1)

# Normalize some variants of big publishers, by count in our dataset, based on
# some of the cases I noticed.
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^(Elsevier|ELSEVIER).+", "Elsevier", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^(Springer|SPRINGER).+", "Springer", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^.*Wiley.+", "Wiley", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^MDPI.+", "MDPI", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^Frontiers.+", "Frontiers", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^Public Library of Science.+", "Public Library of Science", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^PLOS.*", "Public Library of Science", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^Cambridge University Press.+", "Cambridge University Press", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^Taylor (and|&) Francis.*", "Taylor & Francis", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^Oxford University Press.+", "Oxford University Press", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^Emerald.+", "Emerald", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^The Royal Society", "Royal Society", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^CABI.*", "CAB International", regex=True
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^Crop Science Society of America (CSSA)",
    "Crop Science Society of America",
    regex=True,
)
df_final["Publisher"] = df_final["Publisher"].str.replace(
    r"^CSIRO.*",
    "Commonwealth Scientific and Industrial Research Organisation",
    regex=True,
)

# Minor normalization of extents where we have something like pages. Normalize to
# the most common in our set: either "p. 1-12" or "12 p.".
# pp. 1-12 → p. 1-12
# pp.1-12 → p. 1-12
df_final["Pages"] = df_final["Pages"].str.replace(
    r"^(pp\.|pages)\s*", "p. ", regex=True
)
# 32-38 → p. 32-38
df_final["Pages"] = df_final["Pages"].str.replace(
    r"^(\d+\s?)(-|–)(\s?\d+)$", r"p. \1-\3", regex=True
)
# 12p. → 12 p.
df_final["Pages"] = df_final["Pages"].str.replace(r"^(\d+)p\.$", r"\1 p.", regex=True)
# 8 pages → 8 pages
df_final["Pages"] = df_final["Pages"].str.replace(r"\s+pages?$", " p.", regex=True)
# Normalize any Unicode dashes other than "-"
df_final["Pages"] = df_final["Pages"].str.replace(r"(–|—)", "-", regex=True)

# Minor normalization of volumes to strip issues and article numbers.
# v. 213 → 213
df_final["Volume"] = df_final["Volume"].str.replace(r"^v\.\s+", "", regex=True)
# 12(9) → 12
# 10 (4) → 10
df_final["Volume"] = df_final["Volume"].str.replace(
    r"^(\d+)\s*\(.+\).*", r"\1", regex=True
)
# 11:7394 → 11
df_final["Volume"] = df_final["Volume"].str.replace(r"^(\d+):.*", r"\1", regex=True)
# Drop placeholder values like "-" meaning an article is in press
df_final["Volume"] = df_final["Volume"].str.replace(r"^-$", "", regex=True)

# Minor normalization of issues to strip article numbers.
# 1: 106 → 1
df_final["Issue"] = df_final["Issue"].str.replace(r"^(\d+):.*", r"\1", regex=True)
# Drop placeholder values like "-" meaning an article is in press
df_final["Issue"] = df_final["Issue"].str.replace(r"^-$", "", regex=True)

# Retrieve missing affiliations from OpenAlex
logger.info("> Retrieving missing affiliations from OpenAlex...")
df_final["Author affiliations"] = df_final.apply(
    util.retrieve_affiliations_openalex, axis=1
)

# Retrieve missing funders from OpenAlex
logger.info("> Retrieving missing funders from OpenAlex...")
df_final["Funders"] = df_final.apply(util.retrieve_funders_openalex, axis=1)
# Replace OpenAlex's strange use of legacy CGIAR name with CGIAR Trust Fund. For
# the time period in our dataset this is much more correct anyway.
# See: https://openalex.org/funders/F4320329182
df_final["Funders"] = df_final["Funders"].str.replace(
    r"Consortium of International Agricultural Research Centers",
    "CGIAR Trust Fund",
    regex=True,
)

# Normalize CGIAR centers from the mess of affiliations
logger.info("> Normalizing CGIAR affiliations...")
df_final["Author affiliations"] = df_final["Author affiliations"].apply(
    util.normalize_cgiar_affiliations
)
df_final["Author affiliations"] = df_final["Author affiliations"].apply(
    util.deduplicate_subjects
)
# Normalize CGIAR centers in authors, funders, and publishers too
df_final["Authors"] = df_final["Authors"].apply(util.normalize_cgiar_affiliations)
df_final["Funders"] = df_final["Funders"].apply(util.normalize_cgiar_affiliations)
df_final["Publisher"] = df_final["Publisher"].apply(util.normalize_cgiar_affiliations)

# Filter abstracts to err on the side of caution regarding distribution of copy-
# righted material.
logger.info("> Filtering copyrighted abstracts...")
df_final["Abstract"] = df_final.apply(util.filter_abstracts, axis=1)

# Normalize and de-duplicate countries
logger.info("> Normalizing countries...")
df_final["Countries"] = df_final["Countries"].apply(util.normalize_countries)
df_final["Countries"] = df_final["Countries"].apply(util.deduplicate_subjects)

logger.info("> Adding regions...")
df_final["Regions"] = df_final["Countries"].apply(util.add_regions)
df_final["Regions"] = df_final["Regions"].apply(util.deduplicate_subjects)

logger.info("> Adding continents...\n")
df_final["Continents"] = df_final["Countries"].apply(util.add_continents)
df_final["Continents"] = df_final["Continents"].apply(util.deduplicate_subjects)

# Use HTTPS for repository links
df_final["Repository link"] = df_final["Repository link"].str.replace(
    "http://", "https://"
)

# Keep only the columns we want
df_final = df_final.filter(
    items=[
        "Title",
        "Authors",
        "Author affiliations",
        "Abstract",
        "Funders",
        "DOI",
        "Year",
        "ISBN",
        "Journal",
        "ISSN",
        "Volume",
        "Issue",
        "Pages",
        "Publisher",
        "Keywords",
        "Continents",
        "Regions",
        "Countries",
        "Language",
        "Access rights",
        "Usage rights",
        "Type",
        "Repository link",
        "Source",
    ]
)

logger.info("Preparing dataset...")

# Write to a CSV without an index column
df_final.to_csv("data/out/final.csv", index=False)
logger.info(f"> Wrote {df_final.shape[0]} records to data/out/final.csv")
