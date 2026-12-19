import re
import requests
from bs4 import BeautifulSoup

url = "https://www.icaionlineregistration.org/launchbatchdetail.aspx"
session = requests.Session()
http_headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": url,
}

def get_hidden_fields(soup):
    """Extract all hidden ASP.NET fields (__VIEWSTATE, __EVENTVALIDATION, etc.)."""
    fields = {}
    for inp in soup.find_all("input", {"type": "hidden"}):
        name = inp.get("name")
        if name:
            fields[name] = inp.get("value", "")
    return fields

def sendNotification(course_type):
    requests.post(
        os.environ["NTFY_URL"],
        data=f"Seats are opened {course_type} (2027)".encode(),
        headers={
            "Title": "CRITICAL ALERT",
            "Priority": "5"
        }
    )

def check_seats(soup2, course_id):
    payload_search = get_hidden_fields(soup2)
    payload_search.update({
        "__EVENTTARGET": "",
        "__EVENTARGUMENT": "",
        "__LASTFOCUS": "",
        "ddl_reg": "4",
        "ddlPou": "138",
        "ddl_course": course_id,
        "btn_getlist": "Get List",
    })
    r3 = session.post(url, data=payload_search, headers=http_headers)
    result_soup = BeautifulSoup(r3.text, "html.parser")

    table = result_soup.find("table", id="GridView1") or result_soup.find("table")
    if not table:
        return False

    rows = table.find_all("tr")
    if not rows:
        return False

    table_headers = [th.get_text(" ", strip=True).lower() for th in rows[0].find_all(["th", "td"])]
    seat_col_idx = next((i for i, h in enumerate(table_headers) if "available seat" in h), None)
    from_date_col_idx = next((i for i, h in enumerate(table_headers) if "from date" in h), None)

    if seat_col_idx is not None and from_date_col_idx is not None:
        for row in rows[1:]:
            cols = [td.get_text(" ", strip=True) for td in row.find_all(["td", "th"])]
            if len(cols) > max(seat_col_idx, from_date_col_idx):
                seat_val = cols[seat_col_idx].strip()
                from_date_val = cols[from_date_col_idx].strip()

                # Check if From Date contains the year 2027 AND Available Seats > 0
                is_2027 = bool(re.search(r"\b2027\b", from_date_val))
                if is_2027 and seat_val.isdigit() and int(seat_val) > 0:
                    return True
    return False

# Step 1: Initial GET to load the page and get first tokens
r1 = session.get(url, headers=http_headers)
soup1 = BeautifulSoup(r1.text, "html.parser")

# Step 2: First POST to select Region (Southern = 4) so the server loads Chennai (138) into ddlPou
payload_region = get_hidden_fields(soup1)
payload_region.update({
    "__EVENTTARGET": "ddl_reg",
    "__EVENTARGUMENT": "",
    "__LASTFOCUS": "",
    "ddl_reg": "4",
})
r2 = session.post(url, data=payload_region, headers=http_headers)
soup2 = BeautifulSoup(r2.text, "html.parser")

# Step 3 & 4: Check both Orientation (46) and IT (47)
courses = {
    "46": "Orientation",
    "47": "Information Technology",
}

for course_id, course_name in courses.items():
    if check_seats(soup2, course_id):
        print(f"{course_name}: 1")

print("Executed Successfully", flush=True)