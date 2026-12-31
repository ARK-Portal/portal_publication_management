#! python

# main.py

# import necessary libraries
import sys
import os
import re
from dotenv import load_dotenv
import requests
import xml.etree.ElementTree as ET
import pandas as pd
sys.path.append("utils")
from utils import get_ncbi_api_key, harmonize_pub_df
from query_pubmed import query_pubmed
from query_crossref import query_crossref
from synapse import get_all_pubs

# find new pubs, update pub metadata
# write to csv for human-in-the-loop review and PR merge
def main():
  
  all_ark_pubs = get_all_pubs() # returns dict of PMID and DOI lists for stuff already tracked in backend
  
  results = {}
  results['pubmed'] = query_pubmed(tracked_pubs = all_ark_pubs)
  print(f"Pubmed query complete!\n")
  
  if results['pubmed'].shape[0] == 0:
    doi = all_ark_pubs["DOI"]
  else:
    doi = [x for x in all_ark_pubs["DOI"] if x not in list(results['pubmed']['DOI'])]
  
  if len(doi) > 0:
    # query CrossRef for pub metadata by doi for pubs not yet in pubmed
    results['crossref'] = query_crossref(doi)
    print(f"CrossRef query complete! {results['crossref'].shape[0]} results found.")
  
  # Filter out empty DataFrames first
  non_empty_dfs = {k: df for k, df in results.items() if not df.empty}

  # Concatenate safely (falls back to an empty DataFrame if all were empty)
  results = pd.concat(non_empty_dfs) if non_empty_dfs else pd.DataFrame()
  
  if results.empty:
    print("No publications found this round, nothing to report.")
    for fid in ["new_publications.csv", "publication_updates.csv"]:
      if os.path.exists(fid):
        os.remove(fid)
    sys.exit(1)
  else:
    # if there are results, do the following
    results.drop_duplicates(inplace=True, ignore_index=True)
    
    # first find pubs to update
    #pub_updates = results[results['DOI'].isin(doi) == True] # pubs with a DOI that we DO have tracked but don't yet have a PMID
    pub_updates = results[results['DOI'].isin(all_ark_pubs["DOI"]) == True]
    fid = "publication_updates.csv"
    if not pub_updates.empty:
      print(f"{pub_updates.shape[0]} publications updates.")
      
      # expand pub metadata with anno in backend
      df = all_ark_pubs['data']
      df = df.loc[:, ['DOI', 'id', 'associatedDataset']]
      pub_updates = pub_updates.drop(columns = ['associatedDataset'])
      pub_updates = pd.merge(pub_updates, df, on = 'DOI', how = 'left')
      pub_updates = harmonize_pub_df(pub_updates, add = ['id'])
      pub_updates.drop_duplicates(inplace=True, ignore_index=True)
    
    pub_updates.to_csv(fid, index = False)
  else:
    if os.path.exists(fid):
      os.remove(fid)
  
  # then find new pubs
  new_pubs = results[results['DOI'].isin(all_ark_pubs["DOI"]) == False] # pubs with a DOI that we don't have tracked
  fid = "new_publications.csv"
  if not new_pubs.empty:
    new_pubs.drop_duplicates(inplace=True, ignore_index=True)
    print(f"{new_pubs.shape[0]} new publications found.")
    new_pubs.to_csv(fid, index = False)
  else:
    if os.path.exists(fid):
      os.remove(fid)
  
  # update TBD csv
  df = all_ark_pubs['data']
  TBD_pubs = df[(df['name'].str.contains("TBD") == True) | (df['PMID'].str.contains("TBD") == True)]
  
  if pub_updates.shape[0] > 0:
    TBD_pubs = TBD_pubs[TBD_pubs['id'].isin(list(pub_updates['id'])) == False]
  
  TBD_pubs = harmonize_pub_df(TBD_pubs, add = ['id'])
  if TBD_pubs.shape[0] > 0:
    print(f"{TBD_pubs.shape[0]} TBD publications are tracked in backend project already.")
    fid = "TBD_publications.csv"
    TBD_pubs.to_csv(fid, index = False)

if __name__ == "__main__":
  # calling main function
  main()

