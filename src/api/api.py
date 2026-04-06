# dockerize

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pydantic import BaseModel, Field
from pprint import pprint
from typing import List, Optional, Any
from api.database import (
    init_db,
    Profile,
    Analysis,
    QualitativeModel,
    DataSourceModel,
    DataSource,
    DataSourceFilter,
)
from beanie import PydanticObjectId
from pymongo import MongoClient
import pandas as pd
from datetime import datetime

##############################################
HOST = "0.0.0.0"
PORT = 8080
RELOAD = True
##############################################


class ProfileModel(BaseModel):
    id: PydanticObjectId
    name: Optional[str] = None
    qualitative: Optional[List[QualitativeModel]] = None
    data_sources: Optional[List[DataSourceModel]] = None


class ProfileInfo(BaseModel):
    id: PydanticObjectId = Field(..., alias="_id")
    name: str
    created_at: datetime


class Metric(BaseModel):
    filters: Any


class AnalysisConfig(BaseModel):
    id: str
    share: str
    exchange: str
    profile: str
    name: str


class AnalysisInfo(BaseModel):
    id: PydanticObjectId = Field(..., alias="_id")
    share: str
    exchange: str
    profile: str
    name: str
    created_at: datetime
    score: Optional[float] = None


##############################################

app = FastAPI(title="Relativity AI Portfolio API", version="1.0.0")
origins = [
    "http://localhost",
    "http://localhost:5173",
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def start_db():
    await init_db()


##############################################
equities_path = "./assets/nse-equities.csv"
exchanges_path = "./assets/exchanges.csv"

equities = pd.read_csv(equities_path)[["SYMBOL", "NAME"]]
eq_symbols = equities["SYMBOL"].str.lower()
eq_names = equities["NAME"].str.lower()

exchanges = pd.read_csv(exchanges_path)
ex_symbols = exchanges["SYMBOL"].str.lower()
ex_countries = exchanges["COUNTRY"].str.lower()
ex_names = exchanges["NAME"].str.lower()


##############################################


@app.get("/")
def ping():
    return {"ok": 1}


@app.get("/db")
def db_ping():
    client = MongoClient()
    status = client.db_name.command("ping")
    return status


@app.get("/search-shares")
async def search_shares(query: str):
    if not query:
        return equities.head(5).to_dict(orient="records")
    q = query.lower()
    exact_symbol = eq_symbols.eq(q).astype(int)
    exact_name = eq_names.eq(q).astype(int)
    symbol_match = eq_symbols.str.contains(q, na=False, case=False).astype(int)
    names_match = eq_names.str.contains(q, na=False, case=False).astype(int)

    equities["score"] = (
        exact_symbol * 4 + exact_name * 3 + symbol_match * 2 + names_match * 1
    )

    return (
        equities.sort_values("score", ascending=False).head(5).to_dict(orient="records")
    )


@app.get("/search-exchanges")
async def search_shares(query: str):
    if not query:
        return exchanges.head(5).to_dict(orient="records")
    q = query.lower()

    exact_symbol = ex_symbols.eq(q).astype(int)
    exact_name = ex_names.eq(q).astype(int)
    exact_countries = ex_countries.eq(q).astype(int)

    names_match = ex_names.str.contains(q, na=False, case=False).astype(int)
    symbols_match = ex_symbols.str.contains(q, na=False, case=False).astype(int)
    countries_match = ex_countries.str.contains(q, na=False, case=False).astype(int)

    exchanges["score"] = (
        exact_symbol * 4
        + exact_name * 3
        + exact_countries * 3
        + symbols_match * 2
        + names_match * 2
        + countries_match * 2
    )

    return (
        exchanges.sort_values("score", ascending=False)
        .head(5)
        .to_dict(orient="records")
    )


@app.get("/search-profiles")
async def search_shares(query: str):
    if not query:
        return []

    matches = (
        await Profile.find(Profile.name == {"$regex": query, "$options": "i"})
        .project(ProfileInfo)
        .sort(-Profile.name)
        .to_list()
    )
    return matches


@app.get("/list-data-sources")
async def list_data_source():
    sources = await DataSource.find_all().to_list()
    return sources


@app.get("/list-metrics")
async def list_metrics(source: str):
    metrics = (
        await DataSource.find(DataSource.source == source).project(Metric).to_list()
    )
    if metrics:
        return [m["metric"] for m in metrics[0].filters]
    return []


@app.get("/list-tools")
async def list_tools():
    pass


@app.get("/dummy-profile")
def dummy_profile():
    return {
        "qualitative": [
            {
                "param": "Management",
                "content": "Management should be dedicated.",
            },
            {"param": "Growth", "content": "Revenue, EPS, Volume."},
            {"param": "Valuations", "content": "Cheap valuations."},
        ],
        "data_sources": {
            "screener": {
                "pe": "25",
            },
            "trendlyne": {"opp_score": 5},
        },
    }


@app.get("/list-profiles")
async def list_profiles():
    profiles = await Profile.find_all().project(ProfileInfo).to_list()
    return profiles


@app.get("/read-profile")
async def read_profile(id: str):
    profile = await Profile.get(id)
    return profile


@app.get("/create-profile")
async def create_profile(
    name: str = datetime.now().strftime("%Y-%m-%d-%H-%M-%S"),
    qualitative=[],
    data_sources=[],
):
    data = {"name": name, "id": "", "ok": 0, "created_at": ""}
    try:
        profile = Profile(name=name, qualitative=qualitative, data_sources=data_sources)
        await profile.insert()

        print(profile.created_at)

        data["id"] = str(profile.id)
        data["ok"] = 1
        data["created_at"] = profile.created_at
    except Exception as e:
        print(e)
    return data


@app.post("/update-profile")
async def update_profile(profile: ProfileModel):
    p = await Profile.find_one(Profile.id == profile.id)
    if profile.name:
        p.name = profile.name
    if profile.qualitative:
        p.qualitative = profile.qualitative
    if profile.data_sources:
        p.data_sources = profile.data_sources
    await p.save()


@app.post("/delete-profile")
async def delete_profile(profile: ProfileModel):
    try:
        profile = await Profile.get(profile.id)
        await profile.delete()
        return {"ok": 1}
    except Exception as e:
        print(e)
        return {"ok": 0}


@app.post("/create-data-source")
async def create_data_source(source: DataSourceModel):
    ds = DataSource(
        source=source.source,
        image=source.source,
        filters=[
            DataSourceFilter(
                metric=f.metric,
                direction=f.direction,
                threshold=f.threshold,
                upper=f.upper,
                lower=f.lower,
            )
            for f in source.filters
        ],
    )
    await DataSource.insert_many([ds])


@app.post("/delete-data-source")
async def delete_data_source(source: DataSourceModel):
    bar = await DataSource.find_one(DataSource.source == source.source)
    await bar.delete()


@app.post("/update-data-sources")
async def update_data_source(sources: List[DataSourceModel]):

    for source in sources:
        # s = await DataSource.find_one(DataSource._id == source.id)
        s = await DataSource.get(source.id)

        if s:
            if (
                s.source == source.source
                and s.filters == source.filters
                and s.image == source.image
            ):
                continue

            s.source = source.source
            s.filters = source.filters
            s.image = source.image
            await s.save()

        else:
            print(f"No existing datasource called : {source.source}")


@app.get("/create-analysis")
async def create_analysis(
    name: str = "analysis-" + datetime.now().strftime("%Y-%m-%d-%H-%M-%S"),
):
    data = {"name": name, "id": "", "ok": 0, "created_at": ""}
    analysis = Analysis(
        name=name,
        share="",
        exchange="",
        profile="",
        qualitative_scores=[],
        data_sources_scores=[],
    )
    await analysis.insert()

    data["id"] = str(analysis.id)
    data["ok"] = 1
    data["created_at"] = analysis.created_at

    pprint(data)

    return data


@app.get("/list-analysis")
async def list_analysis():
    analysis = await Analysis.find_all().project(AnalysisInfo).to_list()
    return analysis


@app.get("/delete-analysis")
async def delete_analysis(id: str):
    try:
        analysis = await Analysis.get(id)
        await analysis.delete()
        return {"ok": 1}
    except Exception as e:
        print(e)
        return {"ok": 0}


@app.post("/run-analysis")
async def run_analysis(config: AnalysisConfig):

    pprint(config)

    # check if name exists
    analysis = Analysis.get(config.id)
    share = config.share
    exchange = config.exchange
    profile = config.profile
    name = config.name

    # run background analysis task - when completes, update status

    return {"ok": 1}


@app.get("/analysis-status")
async def analysis_status(id: str):
    pass


@app.get("/read-analysis")
async def read_analysis(id: str):
    pass


if __name__ == "__main__":
    uvicorn.run("api:app", host=HOST, port=PORT, reload=RELOAD)
