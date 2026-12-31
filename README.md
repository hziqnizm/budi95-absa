# BUDI95 ABSA

A web system that reads Malay TikTok comments about BUDI95, the Malaysian RON95 fuel subsidy programme, and shows what people talk about and how they feel about it. Each comment gets one policy aspect and one sentiment from a fine-tuned IndoBERT model.

This is my final year project for the Bachelor of Computer Science (Hons.) at Universiti Teknologi MARA (UiTM) Shah Alam. The repository holds the web app, the data, the notebooks and the results of the study.

![The demo collects the comments of a TikTok video, labels them with IndoBERT, shows the sentiment for each aspect, opens the written summary, exports a PDF report and follows the monthly trend](docs/images/demo.gif)

<p align="center"><sub>The comments, labels and scores are real. Waiting times are shortened, and the scraping step and the Gemini summary are from July 2026. <a href="https://cdn.jsdelivr.net/gh/hziqnizm/budi95-absa@main/docs/images/demo.mp4">Watch it in 1080p</a>.</sub></p>

> This is a student project. It is not connected to the Ministry of Domestic Trade and Cost of Living (KPDN) or the Government of Malaysia, and it is not an official BUDI95 service.

## What it does

- **Analyse:** upload a CSV or Excel file, or collect the comments of a TikTok video with Apify.
- **Explore:** see sentiment per aspect, filter every prediction, and follow the trend month by month.
- **Report:** export CSV and PDF files, with an optional written summary from Gemini.
- **Manage:** officers see only their own work, and an admin manages the accounts.

## Results

Three models were trained with the same data and settings, then compared on 450 comments they had not seen:

| Model | Aspect macro F1 | Sentiment macro F1 |
|---|---|---|
| mBERT | 0.6987 | 0.6255 |
| XLM-RoBERTa | 0.7357 | 0.6122 |
| **IndoBERT** | **0.7406** | **0.6849** |

The model labels five aspects:

| Aspect | Question it answers |
|---|---|
| Eligibility | Who qualifies for the subsidy? |
| Adequacy | Is the amount enough? |
| Usage Process | How do people register and use it? |
| Government Trust | Do people trust the government behind it? |
| General | What do people think of the programme overall? |

The public dataset has mentions replaced to protect the commenters. On this version the IndoBERT scores are 0.7381 and 0.6870.

## How it works

![A motorcyclist at a petrol station complains that he got no receipt. His comment enters the pump, slang and emoji become plain words, IndoBERT labels it Usage Process and Negative, it joins 2,999 comments sorted into five aspects, and the pump prints the report as his receipt](docs/images/how-it-works.gif)

<p align="center"><sub>The comment, tokens, 768 numbers and scores are real. Each of the 2,999 squares is one comment with its final label. <a href="https://cdn.jsdelivr.net/gh/hziqnizm/budi95-absa@main/docs/images/how-it-works.mp4">Watch it in 1080p</a>.</sub></p>

| Step | What happens | Code |
|---|---|---|
| Read | Take the comments from a CSV or Excel file, or collect them from a TikTok link | [`upload.py`](app/services/upload.py), [`scraper.py`](app/services/scraper.py) |
| Normalise | Expand slang and turn emoji into words, the same way as in training | [`preprocessing.py`](app/services/preprocessing.py) |
| Label | Give each comment one aspect and one sentiment, with a confidence score | [`inference.py`](app/services/inference.py) |
| Save | Store the comments and their labels in SQLite | [`pipeline.py`](app/services/pipeline.py) |
| Show | Draw the charts and the monthly trend, add an optional Gemini summary, and write the CSV and PDF files | [`trends.py`](app/services/trends.py), [`narrative.py`](app/services/narrative.py), [`reports/`](app/services/reports) |

The app uses Flask, SQLAlchemy, PyTorch, Transformers, Chart.js and ReportLab.

## Run it

Tested with Python 3.12 on Windows and Linux. The server needs about 1 GB of memory.

**1. Install**

```
git clone https://github.com/hziqnizm/budi95-absa.git
cd budi95-absa
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On macOS and Linux, activate with `source .venv/bin/activate`.

**2. Download the model** (498 MB) from [Hugging Face](https://huggingface.co/hziqnizm/budi95-indobert-absa)

```
hf download hziqnizm/budi95-indobert-absa --local-dir model
```

If it answers with `429 Too Many Requests`, run `hf auth login` and try again, or download the files from the Files tab on Hugging Face into `model/`.

**3. Create the settings file**

Copy `.env.example` to `.env`, then run this command and put the result after `SECRET_KEY=`:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

`GEMINI_API_KEY` and `APIFY_API_TOKEN` are optional. Without them, only the written summaries and the TikTok scraper are switched off.

**4. Start**

```
flask create-admin
flask load-demo
flask run
```

Open http://127.0.0.1:5000. `load-demo` is optional. It adds two officers, `officer.north` and `officer.south`, with 9 analyses of real comments, and asks you to choose their password.

An uploaded file needs a `comment` column. `video_url` and `date` are optional, and the monthly trend needs `date`.

## Tests

```
pip install -r requirements-dev.txt
pytest
```

One test runs the model on the 450 test comments and checks the scores above. It is skipped when the model is not downloaded.

## What is in the repository

| Folder | Content |
|---|---|
| `app/` | The web app: `routes/` for the pages, `services/` for the logic |
| `data/` | The comments and labels, described in [data/README.md](data/README.md) |
| `docs/` | The annotation guideline and the two videos on this page |
| `notebooks/` | Data collection, aspect extraction, model training and the LDA stability check |
| `results/` | Tables and charts written by the notebooks |
| `scripts/` | Joins the scraped files into one |
| `tests/` | Automated tests of the app |

The notebooks also need `pip install jupyter gensim matplotlib seaborn scikit-learn`. Training needs a GPU.

## Limitations

- The dataset covers one programme and one platform, so the scores do not carry over to other topics.
- One annotator checked the labels, so agreement between annotators was not measured.
- Only 6.8% of the comments are positive, and sarcasm stays difficult for the model.
- LDA was used only as supporting evidence for the aspects: with other random seeds, the best number of topics ranged from 2 to 10.
- The app runs on SQLite and the Flask development server. It is built for study, not for public hosting.

## License

The code, the notebooks and the model are under the [MIT License](LICENSE). The TikTok comments are not. See [data/README.md](data/README.md) for how they may be used. The BUDI95 logo in the demo belongs to its owner and is not covered either.
