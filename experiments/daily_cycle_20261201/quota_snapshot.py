"""Small authenticated receipt readback, run as a time-bounded subprocess."""
import json
from kaggle.api.kaggle_api_extended import KaggleApi

if __name__ == '__main__':
    api = KaggleApi()
    api.authenticate()
    print(json.dumps([{'ref':str(r.ref), 'status':str(r.status), 'public_score':r.public_score,
        'description':r.description, 'date':str(r.date)}
        for r in api.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra')]))
