#! python

# query_pubmed.py

'''
A set of functions to pubmed for Accelerating Medicines Partnership publications
'''

# import necessary libraries
import sys
import requests
import json
import xml.etree.ElementTree as ET
import pandas as pd
from datetime import datetime
import urllib.parse
from utils import get_ncbi_api_key, finalize_pub_metadata
from synapse import get_grants_data

def get_xmlroot_to_pmid(root):
  pubmed_ids = []
  for child in root.findall('./IdList/Id'):
    pubmed_ids.append(child.text)
  
  pubmed_ids = list(set(pubmed_ids))
  return(pubmed_ids)

def get_xml_grandchild(root):
  data = {}
  for child in root:
    id = child.find('Id').text
    data[id] = {}
    for gchild in child.iter('Item'):
      name = gchild.get('Name')
      data[id][name] = gchild.text
    # clean up
    for x in ['AuthorList', 'Author']:
      if x in data[id].keys():
        del data[id][x]
    
    # compile author data
    authors = [author.text for author in child.findall('.//Item[@Name="Author"]')]
    if len(authors) == 0:
      authors = [author.text for author in child.findall('.//Item[@Name="LastAuthor"]')]
    if authors == [None]:
      data[id]['authors'] = None
      data[id]['FirstAuthorSurname'] = None
    else:
      data[id]['authors'] = ", ".join(authors)
      # get surname of first author
      first_auth = authors[0]
      data[id]['FirstAuthorSurname'] = first_auth.split()[0]
  
  return(data)

def perform_scoped_query(grant_num: str):
  url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
  
  results = []
  today = datetime.now()
  
  search_query = " AND ".join(["".join([grant_num,"[Grants and Funding]"]), 
                        "".join([str(today.year), '[pdat]'])])
  
  query_blocks = {'api_key': get_ncbi_api_key(), 
                  'term': search_query}
  
  query = url + urllib.parse.urlencode(query_blocks)
  query_response = requests.get(query)
  root = ET.fromstring(query_response.content)
  pubmed_ids = get_xmlroot_to_pmid(root)
  
  return pubmed_ids # a list of pmid found for grant_num

def query_pubmed(tracked_pubs):
  
  # perform pubmed query for each grant defined in backend table
  grants = get_grants_data()
  results = []
  for program in grants:
    print(f"Querying pubmed for {program} using associated grant numbers...\n")
    pubmed_ids = [perform_scoped_query(grant) for grant in grants[program]]
    # get unique set of pubmed ids for program (might there be some program overlap in funding use???)
    pubmed_ids = [id for sublist in pubmed_ids for id in sublist]
    pubmed_ids = list(set(pubmed_ids))
    
    if len(pubmed_ids) > 0:
      data = get_pubmed_metadata(pubmed_ids)
      pub_meta = process_pubmed_metadata(data, program)
    
    # remove pubmed ids already cataloged in ARK portal
    pub_meta = pub_meta[pub_meta['PMID'].isin(tracked_pubs['PMID']) ==False]
    n = pub_meta.shape[0]
    if n != 0:
      print(f"Total new publications found for {program}: {n}\n")
      results.append(pub_meta)
    
    pub_meta = pd.concat(results, ignore_index=True)
  
  return pub_meta
  
  # search pubmed for doi not yet with a pmid in synapse
  # this way if a pub gets filtered out by scoped filtering it will still be captured if we have the doi tracked
  doi = [d for d in tracked_pubs['DOI'] if d not in pub_meta['DOI']]
  else:
    doi = tracked_pubs['DOI']
  
  url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
  doi2pmid = []
  for d in doi:
    q = {"db": "pubmed", "retmax": 1, 'api_key': token, "term": d}
    query = url + urllib.parse.urlencode(q)
    query_response = requests.get(query)
    root = ET.fromstring(query_response.content)
    doi2pmid = doi2pmid + get_xmlroot_to_pmid(root)
  
  if len(doi2pmid) > 0:
    more_pub_meta = get_pubmed_metadata(ids = doi2pmid, token = token, scope = None)
    pub_meta = pd.concat([pub_meta, more_pub_meta])
  
  return(pub_meta)

def get_pubmed_metadata(ids: list):
  
  url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?"
  
  query_blocks = {'api_key': get_ncbi_api_key(),
                  'db': "pubmed", 
                  'id': ",".join(ids)}
  query = url + urllib.parse.urlencode(query_blocks)
  
  query_response = requests.get(query)
  root = ET.fromstring(query_response.content)
  
  # extract pub metadata from xml query response
  # return dict of metadata with one key per pubmed id
  data = get_xml_grandchild(root)
  
  return data

def process_pubmed_metadata(data: dict, program: str):
  
  with open('json/metadata_translation.json', 'r') as file:
    metadata_translation = json.load(file)['pubmed']
  
  results = {}
  fields = list(metadata_translation.keys()) + ['Source', 'authors', 'FirstAuthorSurname']
  for x in fields:
    results[x] = []
  
  for id in data:
    for k in results.keys():
      results[k].append(data.get(id, {}).get(k, ''))
  
  results = pd.DataFrame(results)
  results['PMID'] = list(data.keys())

  results['year'] = results['PubDate'].apply(lambda x: x.split()[0])
  x = ['FirstAuthorSurname', 'Source', 'year', 'PMID']
  results['name'] = results[x].apply(lambda row: " ".join([row['FirstAuthorSurname'], row['Source'], row['year'], row['PMID']]), axis = 1)
  results = results.rename(columns = metadata_translation)
  
  # modify identifiers for synapse registry match
  idx = [i for i, x in enumerate(results['PMID']) if x == '']
  results['PMID'] = [''.join(['PMID:', x]) for x in results['PMID']]
  results.loc[idx, 'PMID'] = None
  
  idx = [i for i, x in enumerate(results['PMCID']) if x == '']
  results['PMCID'] = [''.join(['pmc:', x]) for x in results['PMCID']]
  results.loc[idx, 'PMCID'] = None
  
  # add additional columns from annotation template
  # make best guesses about project and
  results = finalize_pub_metadata(results)
  results['program'] = program
  
  return(results)




# END
