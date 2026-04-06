import axios from "axios";

export const runHealthCheck = async () => {

    const API_BASE = import.meta.env.VITE_RELATIVITY_API;

    const api_url = API_BASE + "/"
    const db_url = API_BASE + "/db"

    const data = {
        api: 0,
        db: 0
    }

    await axios.get(api_url)
        .then((response) => {
            data.api = response.data.ok
        })
        .catch((error) => {
            console.log(error)
        })

    await axios.get(db_url)
        .then((response) => {
            data.db = response.data.ok
        })
        .catch((error) => {
            console.log(error)
        })

    return data

}


export const searchEndpoint = async (query: string, url: string) => {

    let options = []

    await axios.get(`${url}?query=${query}`)
        .then((response) => {
            options = response.data
        })
        .catch((error) => {
            console.log(error)
        })

    return options

}

