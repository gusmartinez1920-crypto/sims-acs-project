import pubchempy as pcp
from rdkit import Chem
import json
import urllib.request
import logging

logger = logging.getLogger(__name__)


class PubChemClient:
    def get_data_by_name(self, compound_name):
        """Fetch compound data (CID, SMILES, MW) from PubChem by name."""
        try:
            results = pcp.get_compounds(compound_name, 'name')
            if not results:
                return None
            compound = results[0]
            data = {
                "cid": compound.cid,
                "name": compound_name,
                "smiles": compound.isomeric_smiles,
                "mw": compound.molecular_weight
            }
            # Fetch GHS data using CID
            ghs = self.get_ghs_data(compound.cid)
            data.update(ghs)
            return data
        except Exception as e:
            logger.error(f"PubChem query failed for '{compound_name}': {e}")
            return None

    def get_ghs_data(self, cid):
        """Fetch GHS hazard classification from PubChem PUG View API."""
        ghs_result = {
            "ghs_signal": "N/A",
            "ghs_hazard_statements": "",
            "ghs_precautionary_statements": ""
        }

        try:
            url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON?heading=GHS+Classification"
            req = urllib.request.Request(url, headers={'User-Agent': 'SIMS-Pipeline/1.0'})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))

            # Navigate the nested PUG View JSON
            sections = data.get('Record', {}).get('Section', [])
            for section in sections:
                for sub in section.get('Section', []):
                    heading = sub.get('TOCHeading', '')

                    if heading == 'GHS Hazard Statements':
                        h_statements = self._extract_statements(sub)
                        ghs_result['ghs_hazard_statements'] = '; '.join(h_statements[:5])

                    elif heading == 'GHS Precautionary Statements':
                        p_statements = self._extract_statements(sub)
                        ghs_result['ghs_precautionary_statements'] = '; '.join(p_statements[:5])

                    elif heading == 'Signal':
                        for info in sub.get('Information', []):
                            val = info.get('Value', {}).get('StringWithMarkup', [])
                            if val:
                                ghs_result['ghs_signal'] = val[0].get('String', 'N/A')

            logger.info(f"GHS data retrieved for CID {cid}: signal={ghs_result['ghs_signal']}")

        except urllib.error.HTTPError as e:
            if e.code == 404:
                logger.info(f"No GHS data available for CID {cid}")
            else:
                logger.warning(f"GHS HTTP error for CID {cid}: {e}")
        except Exception as e:
            logger.warning(f"GHS fetch failed for CID {cid}: {e}")

        return ghs_result

    def _extract_statements(self, section):
        """Extract statement strings from PUG View section."""
        statements = []
        for info in section.get('Information', []):
            for val in info.get('Value', {}).get('StringWithMarkup', []):
                text = val.get('String', '')
                if text:
                    # Extract just the code (e.g., "H302" from "H302: Harmful if swallowed")
                    statements.append(text.split(':')[0].strip() if ':' in text else text[:50])
        return statements
