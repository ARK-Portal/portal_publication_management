#! python

# jira.py

'''
A set of functions involving Jira REST API calls/work
'''

# import necessary functions
import sys
import requests
from requests.auth import HTTPBasicAuth
import json
import pandas as pd

sys.path.append("utils")
from utils import get_auth_input

bool_map = {
    "true": True, 
    "false": False, '': False, 'nan': False
}

def create_ticket(publication: dict):
  # create auth header
  email, api_token = get_auth_input(os.getenv("AUTH_USER"))
  auth = HTTPBasicAuth(email, api_token)
  
  url = "https://sagebionetworks.jira.com/rest/api/3/issue/"
  
  headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
  }
  
  payload = json.dumps(define_fields(publication))
  
  response = requests.request("POST", url, data=payload, headers=headers, auth=auth)
  if response.status_code == 201:
    #print(json.dumps(json.loads(response.text), sort_keys=True, indent=4, separators=(",", ": ")))
    print("Ticket for {publication.get('name')} successfully created.")
    #tickets = json.loads(response.text)
    #return tickets
  else:
    print(f"Error encountered trying to create ticket for {publication.get('name')}. Response code {response.status_code} received.")


def define_fields(publication: dict):
  fields = {'fields': {}}
  fields['fields']['summary'] = publication.get("name")
  fields['fields']['project'] = {'id': '12204', 'key': 'AMPAIM'}
  fields['fields']['parent'] = {'key': 'AMPAIM-642'}
  # assign ticket to jessica.vera
  fields['fields']['assignee'] = {"id": "712020:ea1ad194-cdf8-4829-8b73-32ecc229af38"}
  fields['fields']['description'] = get_desc_ADF(publication)
  
  return fields

def get_desc_ADF(publication: dict):
  with open("json/jira_ADF_template.json", 'r') as file:
    ADF = json.load(file)
  
  fields = ['URL', 'title', 'publicationDate', 'authors']
  for i in range(0,len(fields)):
    ADF['content'][i]['content'][0]['text'] = publication.get(fields[i])
    if i == 0:
      ADF['content'][i]['content'][0]['marks'][0]['attrs']['href'] = publication.get(fields[i])
  
  return ADF

def main():
  # read in new pubs csv
  publications = pd.read_csv("new_publications.csv", dtype=object)
  if 'jira' in publications.columns:
    publications.fillna('', inplace = True)
    # Raises a KeyError if an unrecognized string is encountered
    jira = [bool_map[s.strip().lower()] for s in publications['jira'].to_list()]
    publications['jira'] = jira
    publications = publications[publications.jira]
    
    if not publications.empty:
      # transform df into dict for easier downstream use of pub details
      publications['DOI'] = ['ahjfaf', 'avhala']
      publications = publications.set_index('DOI')
      publications = publications.to_dict('index')
      # create a ticket for marked publications
      for DOI in publications:
        create_ticket(publications[DOI])
  else:
    print("No publications marked for ticket creation in Jira. Exiting now...")
    sys.exit(1)

if __name__ == "__main__":
  # calling main function
  main()
