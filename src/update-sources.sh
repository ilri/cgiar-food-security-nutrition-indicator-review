#!/usr/bin/env bash
#
# update-sources.sh v0.0.2
#
# SPDX-License-Identifier: GPL-3.0-only
#
# ---
#
# Script to harvest matching items from repositories to the extent that it is
# possible with APIs and perform secondary filtering of data sources to match
# the inclusion criteria.
#
# Note: repositories running DSpace 7+ are the easiest to harvest because the
# API allows boolean searches directly, but the caveat is that the Solr/Lucene
# backend will perform stemming on search terms, returning items that don't
# exactly match the search terms. For example, if we search for "climate change"
# it will return items where an item has "climatic change".

# Exit on first error
set -o errexit

[[ -z $VIRTUAL_ENV ]] && source .venv/bin/activate

mkdir -p data/raw


echo "Updating CGSpace"

# Last update:
# - 2026-04-01: add books and book chapters
# - 2025-11-10: change NOT dcterms.type:... to AND -dcterms.type:...
# - 2025-11-09: change date range start from 2010 to 2012

./src/dspace2csv.py -s '(cg.contributor.affiliation:("Africa Rice Center" OR "Alliance of Bioversity International and CIAT" OR "Bioversity International" OR "Bioversity International and the International Center for Tropical Agriculture" OR "Center for International Forestry Research" OR "International Center for Agricultural Research in the Dry Areas" OR "International Center for Tropical Agriculture" OR "International Crops Research Institute for the Semi-Arid Tropics" OR "International Food Policy Research Institute" OR "International Institute of Tropical Agriculture" OR "International Livestock Research Institute" OR "International Maize and Wheat Improvement Center" OR "International Potato Center" OR "International Rice Research Institute" OR "International Water Management Institute" OR "World Agroforestry Centre" OR "WorldFish" OR "Accelerating Impacts of CGIAR Climate Research for Africa") OR dc.contributor.author:("Africa Rice Center" OR "Alliance of Bioversity International and CIAT" OR "Bioversity International" OR "Center for International Forestry Research" OR "International Center for Agricultural Research in the Dry Areas" OR "International Center for Tropical Agriculture" OR "International Crops Research Institute for the Semi-Arid Tropics" OR "International Food Policy Research Institute" OR "International Institute of Tropical Agriculture" OR "International Livestock Research Institute" OR "International Maize and Wheat Improvement Center" OR "International Potato Center" OR "International Rice Research Institute" OR "International Water Management Institute" OR "World Agroforestry Centre" OR "WorldFish" OR "Accelerating Impacts of CGIAR Climate Research for Africa") OR cg.contributor.crp:* OR cg.contributor.initiative:*) AND ((dcterms.issued:[2012 TO 2024] AND dcterms.available:[2012 TO 2024]) OR (-dcterms.issued:* AND dcterms.available:[2012 TO 2024]) OR (dcterms.issued:[2012 TO 2024] AND -dcterms.available:*)) AND ("food environment" OR "food security" OR "nutrition security" OR "diet quality" OR "dietary diversity" OR affordability OR "food prices" OR "cost of diet" OR "cost of a healthy diet" OR retail OR vendor OR "market availability" OR "market access" OR "food safety" OR labeling OR marketing OR HFIAS OR HFSSM OR FIES OR HHS OR HDDS OR WDDS OR MDD-W OR MDD OR FCS OR IYCF OR stunting OR wasting OR underweight OR anemia OR haemoglobin OR hemoglobin) AND (baselin* OR midlin* OR endl* OR "monitoring and evaluation" OR "M&E" OR "impact evaluation" OR "impact assessment" OR randomized OR RCT OR "difference-in-differences" OR "quasi-experimental" OR "before-after" OR "follow-up") AND (indicator* OR index OR indices OR score OR scale OR tool OR measure* OR metric*) AND dcterms.type:("Journal Article" OR "Working Paper" OR Preprint OR Thesis OR "Conference Paper" OR Report OR Book OR "Book Chapter") AND -dcterms.type:("Annual Report" OR "Financial Report" OR "Meeting Report" OR "Photo Report")' -f dc.title,dc.contributor.author,cg.contributor.affiliation,cg.contributor.donor,dcterms.abstract,cg.identifier.doi,dcterms.accessRights,dcterms.license,dc.identifier.uri,dcterms.issued,dcterms.available,cg.journal,cg.issn,cg.isbn,dcterms.publisher,cg.volume,cg.issue,dcterms.extent,dcterms.subject,cg.coverage.country,dcterms.language,dcterms.type -o data/raw/cgspace.csv -u https://cgspace.cgiar.org/server/api

csvstat --count data/raw/cgspace.csv


echo "Updating MELSpace"

# Last update:
# - 2026-04-01: add books and book chapters
# - 2025-11-10: change NOT dc.type:... to AND -dc.type:...
# - 2025-11-09: change date range start from 2010 to 2012

./src/dspace2csv.py -s '(cg.contributor.affiliation:("Africa Rice Center" OR "Alliance of Bioversity International and CIAT" OR "Bioversity International" OR "Bioversity International and the International Center for Tropical Agriculture" OR "Center for International Forestry Research" OR "International Center for Agricultural Research in the Dry Areas" OR "International Center for Tropical Agriculture" OR "International Crops Research Institute for the Semi-Arid Tropics" OR "International Food Policy Research Institute" OR "International Institute of Tropical Agriculture" OR "International Livestock Research Institute" OR "International Maize and Wheat Improvement Center" OR "International Potato Center" OR "International Rice Research Institute" OR "International Water Management Institute" OR "World Agroforestry Centre" OR "WorldFish" OR "Accelerating Impacts of CGIAR Climate Research for Africa") OR cg.contributor.crp:* OR cg.contributor.initiative:*) AND ((dcterms.issued:[2012 TO 2024] AND dcterms.available:[2012 TO 2024]) OR (-dcterms.issued:* AND dcterms.available:[2012 TO 2024]) OR (dcterms.issued:[2012 TO 2024] AND -dcterms.available:*)) AND ("food environment" OR "food security" OR "nutrition security" OR "diet quality" OR "dietary diversity" OR affordability OR "food prices" OR "cost of diet" OR "cost of a healthy diet" OR retail OR vendor OR "market availability" OR "market access" OR "food safety" OR labeling OR marketing OR HFIAS OR HFSSM OR FIES OR HHS OR HDDS OR WDDS OR MDD-W OR MDD OR FCS OR IYCF OR stunting OR wasting OR underweight OR anemia OR haemoglobin OR hemoglobin) AND (baselin* OR midlin* OR endl* OR "monitoring and evaluation" OR "M&E" OR "impact evaluation" OR "impact assessment" OR randomized OR RCT OR "difference-in-differences" OR "quasi-experimental" OR "before-after" OR "follow-up") AND (indicator* OR index OR indices OR score OR scale OR tool OR measure* OR metric*) AND dc.type:("Journal Article" OR "Working Paper" OR Preprint OR Thesis OR "Conference Paper" OR Report OR Book OR "Book Chapter") AND -dc.type:"Donor Report"' -f dc.title,dc.creator,dc.contributor,cg.contributor.center,cg.contributor.funder,dc.description.abstract,cg.identifier.doi,dc.identifier.status,dc.rights,dc.identifier.uri,dcterms.issued,dcterms.available,cg.journal,cg.issn,cg.isbn,dc.publisher,cg.volume,cg.issue,dcterms.extent,cg.subject.agrovoc,dc.subject,cg.coverage.country,dc.language,dc.type -o data/raw/melspace.csv -u https://repo.mel.cgiar.org/server/api

csvstat --count data/raw/melspace.csv


echo "Updating WorldFish"

# Last update:
# - 2026-04-01: add books and book chapters
# - 2025-11-10: change NOT dc.type:... to AND -dc.type:...
# - 2025-11-09: change date range start from 2010 to 2012

./src/dspace2csv.py -s '(cg.contributor.affiliation:("Africa Rice Center" OR "Alliance of Bioversity International and CIAT" OR "Bioversity International" OR "Bioversity International and the International Center for Tropical Agriculture" OR "Center for International Forestry Research" OR "International Center for Agricultural Research in the Dry Areas" OR "International Center for Tropical Agriculture" OR "International Crops Research Institute for the Semi-Arid Tropics" OR "International Food Policy Research Institute" OR "International Institute of Tropical Agriculture" OR "International Livestock Research Institute" OR "International Maize and Wheat Improvement Center" OR "International Potato Center" OR "International Rice Research Institute" OR "International Water Management Institute" OR "World Agroforestry Centre" OR "WorldFish" OR "Accelerating Impacts of CGIAR Climate Research for Africa") OR cg.contributor.crp:* OR cg.contributor.initiative:*) AND dc.date.issued:[2012 TO 2024] AND ("food environment" OR "food security" OR "nutrition security" OR "diet quality" OR "dietary diversity" OR affordability OR "food prices" OR "cost of diet" OR "cost of a healthy diet" OR retail OR vendor OR "market availability" OR "market access" OR "food safety" OR labeling OR marketing OR HFIAS OR HFSSM OR FIES OR HHS OR HDDS OR WDDS OR MDD-W OR MDD OR FCS OR IYCF OR stunting OR wasting OR underweight OR anemia OR haemoglobin OR hemoglobin) AND (baselin* OR midlin* OR endl* OR "monitoring and evaluation" OR "M&E" OR "impact evaluation" OR "impact assessment" OR randomized OR RCT OR "difference-in-differences" OR "quasi-experimental" OR "before-after" OR "follow-up") AND (indicator* OR index OR indices OR score OR scale OR tool OR measure* OR metric*) AND dc.type:("Journal Article" OR "Working Paper" OR Preprint OR Thesis OR "Conference Paper" OR Report OR Book OR "Book Chapter") AND -dc.type:"Donor Report"' -f dc.title,dc.creator,cg.contributor.affiliation,dc.description.abstract,dc.date.issued,dc.subject,cg.subject.agrovoc,dc.identifier.uri,dc.identifier.doi,cg.identifier.status,dc.rights,cg.coverage.country,dc.language,dc.source,dc.identifier.issn,dc.identifier.isbn,dc.publisher,cg.contributor.funder,dc.type -o data/raw/worldfish.csv -u https://digitalarchive.worldfishcenter.org/server/api

csvstat --count data/raw/worldfish.csv


echo "Updating CIFOR"

# Last update:
# - 2026-04-01: add books and book chapters
# - 2025-11-09: change date range start from 2010 to 2012
#
# CIFOR's repository has non-CGIAR content so we need to be a bit careful. Their
# metadata for authors, affiliations, centers, etc is reasonably complete, but I
# had problems with larger boolean queries (likely due to server configuration).
# We fall back to best-effort matching of centers in all metadata in addition to
# the other criteria.

./src/dspace2csv.py -s '(("Africa Rice Center" OR "Alliance of Bioversity International and CIAT" OR "Bioversity International" OR "Bioversity International and the International Center for Tropical Agriculture" OR "Center for International Forestry Research" OR "International Center for Agricultural Research in the Dry Areas" OR "International Center for Tropical Agriculture" OR "International Crops Research Institute for the Semi-Arid Tropics" OR "International Food Policy Research Institute" OR "International Institute of Tropical Agriculture" OR "International Livestock Research Institute" OR "International Maize and Wheat Improvement Center" OR "International Potato Center" OR "International Rice Research Institute" OR "International Water Management Institute" OR "World Agroforestry Centre" OR "WorldFish" OR "Accelerating Impacts of CGIAR Climate Research for Africa") OR cg.contributor.crp:* OR cg.contributor.initiative:*) AND ((dcterms.issued:[2012 TO 2024] AND dcterms.available:[2012 TO 2024]) OR (-dcterms.issued:* AND dcterms.available:[2012 TO 2024]) OR (dcterms.issued:[2012 TO 2024] AND -dcterms.available:*)) AND ("food environment" OR "food security" OR "nutrition security" OR "diet quality" OR "dietary diversity" OR affordability OR "food prices" OR "cost of diet" OR "cost of a healthy diet" OR retail OR vendor OR "market availability" OR "market access" OR "food safety" OR labeling OR marketing OR HFIAS OR HFSSM OR FIES OR HHS OR HDDS OR WDDS OR MDD-W OR MDD OR FCS OR IYCF OR stunting OR wasting OR underweight OR anemia OR haemoglobin OR hemoglobin) AND (baselin* OR midlin* OR endl* OR "monitoring and evaluation" OR "M&E" OR "impact evaluation" OR "impact assessment" OR randomized OR RCT OR "difference-in-differences" OR "quasi-experimental" OR "before-after" OR "follow-up") AND (indicator* OR index OR indices OR score OR scale OR tool OR measure* OR metric*) AND dc.type:("Journal Article" OR "Working Paper" OR Preprint OR Thesis OR "Conference Paper" OR Report OR Book OR Chapter)' -f dc.title,dc.contributor.author,dc.type,dcterms.issued,dcterms.available,dc.identifier.uri,dc.identifier.doi,dc.subject,cg.subject.cifor,cg.contributor.affiliation,cg.contributor.center,cg.contributor.donor,cg.coverage.country,dc.type.refereed,dc.description.abstract,dc.source.title,dc.identifier.issn,dc.identifier.isbn,dc.source.volume,dc.source.issue,dc.publisher.name,dc.type.isi,dc.language,dc.language.iso,dc.rights,dc.rights.uri,dc.format.extent,dc.source.page -o data/raw/cifor.csv -u https://data.cifor-icraf.org/dspace_restapi/api

csvstat --count data/raw/cifor.csv

echo "Updating CIMMYT"

# Last update:
# - 2025-11-10: change NOT dc.type:... to AND -dc.type:...
# - 2025-11-09: change date range start from 2010 to 2012
#
# CIMMYT has poor affiliation metadata and inconsistent tagging in general,
# so we assume everything here is CGIAR funded or affiliated and use broad
# search terms for our indicators criteria.

./src/dspace2csv.py -s 'dc.date.issued:[2012 TO 2024] AND ("food environment" OR "food security" OR "nutrition security" OR "diet quality" OR "dietary diversity" OR affordability OR "food prices" OR "cost of diet" OR "cost of a healthy diet" OR retail OR vendor OR "market availability" OR "market access" OR "food safety" OR labeling OR marketing OR HFIAS OR HFSSM OR FIES OR HHS OR HDDS OR WDDS OR MDD-W OR MDD OR FCS OR IYCF OR stunting OR wasting OR underweight OR anemia OR haemoglobin OR hemoglobin) AND (baselin* OR midlin* OR endl* OR "monitoring and evaluation" OR "M&E" OR "impact evaluation" OR "impact assessment" OR randomized OR RCT OR "difference-in-differences" OR "quasi-experimental" OR "before-after" OR "follow-up") AND (indicator* OR index OR indices OR score OR scale OR tool OR measure* OR metric*) AND dc.type:(Article OR "Working Paper" OR "Conference Paper" OR Report OR Book OR "Book Chapter") AND -dc.type:("Annual Report" OR "Financial Report")' -f dc.title,dc.creator,dc.creator.corporate,dc.relation.funderName,dc.identifier.uri,dc.identifier.doi,dc.date.issued,dc.description,dc.description.abstract,dcterms.description,dc.subject.agrovoc,dc.subject.other,dc.publisher,dcterms.publisher,dc.source.issn,dc.source.isbn,dc.source.journal,dc.source.volume,dc.source.issue,dc.description.pages,dc.rights.accesslevel,dc.language,dcterms.language,dc.coverage.countryfocus,dc.type -o data/raw/cimmyt.csv -u https://repository.cimmyt.org/server/api

# Abstract
#   - dc.description.abstract: 3000
#   - dc.description: 2800
#   - dcterms.description: 1500

# Language
#   - dc.language: 7200 results
#   - dcterms.language: 2100 results


csvstat --count data/raw/cimmyt.csv

echo "Updating ICRISAT"

# Last update:
# - 2025-11-09: change date range start from 2010 to 2012

# ICRISAT's repository uses eprints and I couldn't figure out how to use boolean
# search for our large search terms along with other fields like date and type.
# Instead, we export all the search results and post filter with csvgrep. As far
# as I understand, the eprints simple search searches across title, abstract, and
# uncontrolled subjects by default, so this *should* be comparable to our other
# searches.
#
# See search page:
#
# https://oar.icrisat.org/cgi/search/archive/simple?screen=Search&dataset=archive&order=&q=%28%22food+environment%22+OR+%22food+security%22+OR+%22nutrition+security%22+OR+%22diet+quality%22+OR+%22dietary+diversity%22+OR+affordability+OR+%22food+prices%22+OR+%22cost+of+diet%22+OR+%22cost+of+a+healthy+diet%22+OR+retail+OR+vendor+OR+%22market+availability%22+OR+%22market+access%22+OR+%22food+safety%22+OR+labeling+OR+marketing+OR+HFIAS+OR+HFSSM+OR+FIES+OR+HHS+OR+HDDS+OR+WDDS+OR+MDD-W+OR+MDD+OR+FCS+OR+IYCF+OR+stunting+OR+wasting+OR+underweight+OR+anemia+OR+haemoglobin+OR+hemoglobin%29+AND+%28baseline+OR+midline+OR+endline+OR+%22monitoring+and+evaluation%22+OR+%22M%26E%22+OR+%22impact+evaluation%22+OR+%22impact+assessment%22+OR+randomized+OR+RCT+OR+%22difference-in-differences%22+OR+%22quasi-experimental%22+OR+%22before-after%22+OR+%22follow-up%22%29+AND+%28indicator+OR+index+OR+indices+OR+score+OR+scale+OR+tool+OR+measure+OR+metric%29&_action_search=Search

curl -s 'https://oar.icrisat.org/cgi/search/archive/simple/export_icrisat_JSON.js?screen=Search&dataset=archive&_action_export=1&output=JSON&exp=0%7C1%7C%7Carchive%7C-%7Cq%3A%3AALL%3AIN%3A(%22food+environment%22+OR+%22food+security%22+OR+%22nutrition+security%22+OR+%22diet+quality%22+OR+%22dietary+diversity%22+OR+affordability+OR+%22food+prices%22+OR+%22cost+of+diet%22+OR+%22cost+of+a+healthy+diet%22+OR+retail+OR+vendor+OR+%22market+availability%22+OR+%22market+access%22+OR+%22food+safety%22+OR+labeling+OR+marketing+OR+HFIAS+OR+HFSSM+OR+FIES+OR+HHS+OR+HDDS+OR+WDDS+OR+MDD-W+OR+MDD+OR+FCS+OR+IYCF+OR+stunting+OR+wasting+OR+underweight+OR+anemia+OR+haemoglobin+OR+hemoglobin)+AND+(baseline+OR+midline+OR+endline+OR+%22monitoring+and+evaluation%22+OR+%22M%26E%22+OR+%22impact+evaluation%22+OR+%22impact+assessment%22+OR+randomized+OR+RCT+OR+%22difference-in-differences%22+OR+%22quasi-experimental%22+OR+%22before-after%22+OR+%22follow-up%22)+AND+(indicator+OR+index+OR+indices+OR+score+OR+scale+OR+tool+OR+measure+OR+metric)%7C-%7C&n=&cache=' -o data/raw/icrisat.json

# Convert from JSON to CSV
./src/icrisat_json_to_csv.py

# Filter by date and publication type since we only used a simple search above
csvgrep -c "Publication date" -r '^(201[2-9]|202[0-4])' data/raw/icrisat.csv \
    | csvgrep -c Type -r '(article|book|book_section|conference_item|thesis|Working Paper|Report)' \
    | tee data/raw/icrisat-filtered.csv \
    | csvstat --count

# vim: set expandtab:ts=4:sw=4:bs=2
