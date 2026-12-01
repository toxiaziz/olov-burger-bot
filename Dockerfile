FROM python:3.13-slim

WORKDIR /app
COPY . .
RUN python -m pip install --upgrade pip \
    && python -m pip install -r food_bot_extracted/food_bot/requirements.txt

EXPOSE 8080
CMD ["python", "bot.py"]
