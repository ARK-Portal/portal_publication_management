#! python

# synapse.py

'''
A set of functions involving Synapse Client actions
'''

# import necessary functions
import sys
import synapseclient
import pandas as pd
import synapseutils
from synapseclient.models import query, File
syn = synapseclient.login(silent =True)

def get_all_pubs():
  '''
  returns dict of PMID and DOI lists for stuff already tracked in backend 
  entity view 'All Publications'
  '''
  
  print("Getting publications from Synapse... ")
  
  df = query("SELECT * from syn64429484")
  for c in ['associatedDataset', 'has_correction']:
    df[c] = df[c].apply(lambda x: str(x).strip("[]'"))
  
  out = {'PMID': [], 'DOI': [], 'data': df}
  pmid = df[df.PMID.str.match("^PMID:") == True]
  out['PMID'] = list(set(list(pmid.PMID)))
  #out['PMID'] = [item.replace("PMID:", "") for item in out['PMID']]
  
  # only return DOI for pubs without a PMID 
  # this way we query CrossRef for pubs not yet in pubmed
  doi = df[df.PMID.str.match("^PMID:") != True] # remove pubs with PMID
  doi = doi[doi.DOI.str.match("^10") == True] # then select those with DOI
  out['DOI'] = list(set(list(doi.DOI)))
  
  return(out) # returns a dict of PMID and DOI and pub metadata as a df

def get_grants_data():
  """
  Get dict of grant numbers and associated program from synapse Table
  
  Returns:
      set: dict of list of strings of grant numbers
  """
  print("Getting grant numbers from Synapse... ")
  df = query("select * from syn79233171", include_row_id_and_row_version = False)
  programs = list(set(df.program.to_list()))
  out = {}
  
  for program in programs:
    x = df[df.program == program]
    out.update({program: x.grantNumber.to_list()})
  
  return(out)




# END
  
