# Contributing

Thanks for considering a contribution.

## Development

```bash
python -m pip install -r requirements.txt
copy scripts\config.example.json scripts\config.json
python -m streamlit run scripts\streamlit_app.py
```

Keep real API keys in `scripts/config.json` or environment variables only. Do not commit generated images, local history, logs, or secrets.

## Checks

Before opening a pull request, run:

```bash
python -m py_compile scripts\streamlit_app.py scripts\image_gen.py scripts\remove_chroma_key.py
```

If you change UI behavior, test the Streamlit app locally at `http://127.0.0.1:8501`.

## Pull Requests

- Keep changes focused.
- Include a short description of the user-facing behavior.
- Mention whether real API calls were tested or mocked.
- Avoid unrelated formatting churn.
