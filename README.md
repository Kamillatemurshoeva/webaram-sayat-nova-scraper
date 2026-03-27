# WebARAM Sayat Nova Scraper

This project extracts structured metadata from the WebARAM collection:

https://webaram.com/en/thematique-musique/sayat-nova

It is part of **Open Data Armenia**, an initiative focused on collecting, cleaning, and publishing structured datasets related to Armenian cultural heritage worldwide.

## About the collection

The **Sayat Nova** collection brings together recordings related to Sayat-Nova and Armenian musical heritage preserved through the WebARAM platform.

The collection includes item pages with metadata and audio playback, and may contain:
- song titles and translated titles
- recording descriptions
- year information
- format and vinyl side
- editor information
- musical styles
- musicians and instruments
- track duration
- audio links

## Output

The scraper generates structured datasets in:

- CSV
- JSONL

## Fields

title  
item_url  
description  
translated_title  
year  
format  
face  
editor  
styles  
musicians  
instruments  
duration  
audio_url  

## Data approach

The dataset is cleaned to keep only useful metadata.

Removed from the final export:
- navigation and interface text
- repeated labels
- decorative website content
- non-metadata page noise
- redundant fields not useful for structured analysis

This makes the dataset suitable for:
- digital humanities research
- Armenian music heritage studies
- archival exploration
- metadata analysis
- public history and cultural heritage projects

## Usage

Install dependencies:

pip install -r requirements.txt

Run scraper:

python main.py

Generate repository documents:

python documents.py


## Rights

This repository contains **metadata only**.

All copyrights belong to their respective owners and source institutions.

This repository does not claim ownership of any original audio, recordings, images, texts, or collection materials hosted by the source website.
