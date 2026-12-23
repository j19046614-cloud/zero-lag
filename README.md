# Bot de señales BingX · Zero-Lag MA × T3 Velocity

Analiza los futuros perpetuos USDT de BingX y envía señales a Telegram.
**No abre operaciones** y no necesita API key de BingX.

## Estrategia
- 🟩 LONG: Zero-Lag MA cambia a verde y T3 Velocity está en verde.
- 🟥 SHORT: Zero-Lag MA cambia a rojo y T3 Velocity está en rojo.
- Stop: mínimo/máximo de las últimas 10 velas + 0,2 ATR.
- Objetivos: 2R y 3R.
- Solo velas cerradas (la señal no se repinta).

Color = pendiente de la línea (sube = verde, baja = rojo). Zero-Lag es la ZLEMA de Ehlers
y "T3 Velocity" es la pendiente de la T3 de Tillson. Existen otras versiones en TradingView:
compara algunas señales con tu gráfico.

## Cierre y aprendizaje
- Cada señal se sigue como operación **virtual** y se cierra al tocar el stop o el objetivo
  (`TP1_R`, 2R). El bot avisa del cierre y del acumulado. No toca tu cuenta de BingX:
  tus órdenes reales las pones y cierras tú.
- Se revisa al cierre de cada vela, así que el aviso puede llegar con minutos de retraso.
- Aprendizaje: si una moneda, en una dirección, acumula resultado negativo en sus últimas
  10 operaciones (mínimo 5), deja de avisar. La sigue en silencio y la reactiva si mejora.
  Ajustes: `LEARN_WINDOW`, `LEARN_MIN_TRADES`. Es un filtro estadístico, no una IA,
  y no garantiza mejores resultados.
- **En Railway añade un Volume** en `/data` y `STATE_FILE=/data/state.json`;
  sin él, el historial se borra en cada despliegue.

## 1. Telegram
1. Habla con **@BotFather**, usa `/newbot` y copia el token.
2. Escribe un mensaje a tu bot (o añádelo como administrador a tu canal).
3. Abre `https://api.telegram.org/bot<TOKEN>/getUpdates` y copia `chat.id`
   (en canales empieza por `-100`).

## 2. GitHub
Descomprime el ZIP, entra en la carpeta y ejecuta (con un repositorio vacío ya creado):

    git init
    git add .
    git commit -m "bot inicial"
    git branch -M main
    git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
    git push -u origin main

Si subes los archivos por la web, incluye también los que empiezan por punto.
Nunca subas `.env`.

## 3. Railway
1. New Project → Deploy from GitHub repo → elige el repositorio.
2. En **Variables** añade `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`
   (las demás son opcionales, ver `.env.example`).
3. Deploy. Recibirás el mensaje "Bot iniciado". No necesita dominio ni puerto.
4. Necesario para conservar el historial: añade un Volume en `/data`
   y la variable `STATE_FILE=/data/state.json`.

Si BingX falla por bloqueo de región, cambia la región del servicio en Railway.

## Uso local
    pip install -r requirements.txt
    cp .env.example .env      # rellena token y chat id
    python main.py

## Backtest (hazlo antes de usar dinero)
    python backtest.py --top 30 --tf 15m --rr 2
    python backtest.py --top 30 --tf 1h --rr 3

**R medio** es la ganancia media por operación en múltiplos del riesgo. Si es negativo,
esa configuración habría perdido. Incluye una comisión estimada; no incluye
deslizamiento ni funding.

## Avisos
- Escanear todas las monedas tarda unos minutos, así que algunas señales llegan con retraso:
  comprueba el precio antes de entrar. Con velas de menos de 15m, filtra con `MIN_VOLUME_USDT`.
- Se envían como máximo 20 señales por escaneo, las de más volumen
  (`MAX_SIGNALS_PER_SCAN=0` para todas).
- No es consejo financiero. Operar con apalancamiento puede hacerte perder tu capital.
