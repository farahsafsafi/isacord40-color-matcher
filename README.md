# Isacord 40 Color Matcher V2

## Features
- 390-color Isacord 40 RGB database
- Single HEX → closest Isacord 40 matches
- CIEDE2000 (ΔE00) ranking
- Bulk CSV / Excel conversion
- Paste multiple HEX values
- SVG color extraction from fill/stroke/style HEX values
- CSV/XLSX thread database import, replacement and export

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Database format
Required columns:
`code,r,g,b`

Optional:
`name`

Example:
```csv
code,name,r,g,b
5643,Green Dust,33,91,51
```

The included 390-color dataset uses published RGB reference values for Isacord 40. Treat digital RGB as a matching reference, not a substitute for physical thread verification.
