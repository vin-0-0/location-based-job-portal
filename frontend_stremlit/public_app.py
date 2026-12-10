
import html
import os

import folium
import requests
import streamlit as st
from streamlit_folium import st_folium


API_URL = os.getenv(
    "PUBLIC_JOBS_API_URL",
    "http://127.0.0.1:8000/api/v1/public/jobs",
)

st.set_page_config(
    page_title="Job Map | Discover Jobs",
    page_icon="📍",
    layout="wide",
)

st.title("📍 Discover Jobs Near You")
st.caption("Explore opportunities by location, skills, and work preferences.")


@st.cache_data(ttl=60)
def fetch_jobs():
    response = requests.get(API_URL, params={"limit": 100, "offset": 0}, timeout=15)
    response.raise_for_status()
    return response.json()


def money(value, currency="INR"):
    if value is None:
        return None

    if currency == "INR":
        return f"₹{value:,.0f}"

    return f"{currency} {value:,.0f}"


def salary_text(job):
    low = money(job.get("salary_min"), job.get("salary_currency") or "INR")
    high = money(job.get("salary_max"), job.get("salary_currency") or "INR")

    if low and high:
        return f"{low} – {high}"
    if low:
        return f"From {low}"
    if high:
        return f"Up to {high}"

    return "Salary not specified"


def get_branches(job):
    return job.get("branches") or []


def get_tags(job):
    return job.get("tags") or []


def job_matches(job, city, tag, employment_type, work_mode):
    branches = get_branches(job)
    tags = get_tags(job)

    if city != "All cities":
        if not any(b.get("city") == city for b in branches):
            return False

    if tag != "All skills":
        if not any(t.get("name") == tag for t in tags):
            return False

    if employment_type != "All employment types":
        if job.get("employment_type") != employment_type:
            return False

    if work_mode != "All work modes":
        if job.get("work_mode") != work_mode:
            return False

    return True


try:
    payload = fetch_jobs()
    jobs = payload.get("items", [])
except requests.RequestException as exc:
    st.error(
        "Could not load jobs from the API. Make sure the FastAPI server "
        "is running and the public jobs endpoint is reachable."
    )
    st.code(str(exc))
    st.stop()
except (ValueError, TypeError) as exc:
    st.error(f"The API returned data in an unexpected format: {exc}")
    st.stop()


# Build filter options from the returned jobs.
cities = sorted({
    branch["city"]
    for job in jobs
    for branch in get_branches(job)
    if branch.get("city")
})

tag_names = sorted({
    tag["name"]
    for job in jobs
    for tag in get_tags(job)
    if tag.get("name")
})

employment_types = sorted({
    job["employment_type"]
    for job in jobs
    if job.get("employment_type")
})

work_modes = sorted({
    job["work_mode"]
    for job in jobs
    if job.get("work_mode")
})


# Filter controls.
st.sidebar.header("Filter jobs")

selected_city = st.sidebar.selectbox(
    "City",
    ["All cities"] + cities,
)

selected_tag = st.sidebar.selectbox(
    "Skill / tag",
    ["All skills"] + tag_names,
)

selected_employment = st.sidebar.selectbox(
    "Employment type",
    ["All employment types"] + employment_types,
)

selected_work_mode = st.sidebar.selectbox(
    "Work mode",
    ["All work modes"] + work_modes,
)

if st.sidebar.button("Refresh jobs"):
    fetch_jobs.clear()
    st.rerun()


filtered_jobs = [
    job for job in jobs
    if job_matches(
        job,
        selected_city,
        selected_tag,
        selected_employment,
        selected_work_mode,
    )
]

# Display the map and job details.
st.subheader(f"{len(filtered_jobs)} matching job(s)")

map_jobs = []
for job in filtered_jobs:
    branches = get_branches(job)

    if selected_city != "All cities":
        branches = [
            branch for branch in branches
            if branch.get("city") == selected_city
        ]

    for branch in branches:
        try:
            latitude = float(branch["latitude"])
            longitude = float(branch["longitude"])
        except (KeyError, TypeError, ValueError):
            continue

        # Ignore invalid coordinates.
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            continue

        map_jobs.append((job, branch, latitude, longitude))


if map_jobs:
    avg_lat = sum(item[2] for item in map_jobs) / len(map_jobs)
    avg_lon = sum(item[3] for item in map_jobs) / len(map_jobs)

    job_map = folium.Map(
        location=[avg_lat, avg_lon],
        zoom_start=11 if len(map_jobs) == 1 else 5,
        control_scale=True,
    )

    bounds = []

    for job, branch, latitude, longitude in map_jobs:
        title = html.escape(job.get("title") or "Untitled job")
        company = html.escape(
            (job.get("company") or {}).get("name") or "Company not specified"
        )
        city_name = html.escape(branch.get("city") or "Location not specified")
        branch_name = html.escape(branch.get("branch_name") or "")
        salary = html.escape(salary_text(job))

        application_url = job.get("application_url")
        external_url = job.get("external_url")

        links = ""
        if application_url and application_url.startswith(("https://", "http://")):
            safe_url = html.escape(application_url, quote=True)
            links += (
                f'<p><a href="{safe_url}" target="_blank" '
                f'rel="noopener noreferrer">Apply for this job</a></p>'
            )

        if external_url and external_url.startswith(("https://", "http://")):
            safe_url = html.escape(external_url, quote=True)
            links += (
                f'<p><a href="{safe_url}" target="_blank" '
                f'rel="noopener noreferrer">Original job posting</a></p>'
            )

        popup_html = f"""
        <div style="width: 230px">
            <strong>{title}</strong>
            <p>{company}</p>
            <p>{city_name} {("— " + branch_name) if branch_name else ""}</p>
            <p>{salary}</p>
            {links}
        </div>
        """

        folium.Marker(
            location=[latitude, longitude],
            tooltip=f"{title} — {company}",
            popup=folium.Popup(popup_html, max_width=300),
        ).add_to(job_map)

        bounds.append([latitude, longitude])

    if len(bounds) > 1:
        job_map.fit_bounds(bounds)

    st_folium(
        job_map,
        use_container_width=True,
        height=520,
        returned_objects=[],
    )
else:
    st.info(
        "No mapped locations match these filters. Check whether the jobs "
        "have branch coordinates, or try changing your filters."
    )


st.divider()
st.subheader("Job listings")

if not filtered_jobs:
    st.write("No jobs match your selected filters.")
else:
    for job in filtered_jobs:
        company = job.get("company") or {}
        branches = get_branches(job)

        if selected_city != "All cities":
            branches = [
                branch for branch in branches
                if branch.get("city") == selected_city
            ]

        location_names = [
            f'{b.get("city", "Unknown city")} — {b.get("branch_name", "Office")}'
            for b in branches
        ]
        location_text = ", ".join(location_names) or "Location not specified"

        tag_text = ", ".join(
            tag.get("name", "")
            for tag in get_tags(job)
            if tag.get("name")
        ) or "No tags"

        with st.expander(
            f'{job.get("title", "Untitled job")} · '
            f'{company.get("name", "Company not specified")}'
        ):
            st.write(job.get("description") or "No description provided.")
            st.write(f"**Location:** {location_text}")
            st.write(f"**Salary:** {salary_text(job)}")
            st.write(
                f'**Employment:** {job.get("employment_type", "Not specified")}'
            )
            st.write(f'**Work mode:** {job.get("work_mode", "Not specified")}')
            st.write(f"**Skills:** {tag_text}")

            application_url = job.get("application_url")
            external_url = job.get("external_url")

            if application_url and application_url.startswith(("https://", "http://")):
                st.link_button("Apply for this job", application_url)

            if external_url and external_url.startswith(("https://", "http://")):
                st.markdown(f"[View original posting]({external_url})")
