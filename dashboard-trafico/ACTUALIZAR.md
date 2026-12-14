# Tablero de tráfico Opérate + Laser House: actualización diaria

Carpeta: `dashboard-trafico/` del repo. El tablero muestra SOLO el mes en curso (del 1 hasta ayer). Todo lo que viene de Meta se regenera cada día; lo que no viene de Meta está en `manual.json`.

## Pasos (lo hace la tarea programada cada mañana)

1. Con el conector de Meta Ads (Facebook MCP), cuentas COP:
   - Opérate = `370928682396099` (Operate 24 /2) → `raw/op.json`
   - Laser House = `317977900636843` (Láser house) → `raw/lh.json`
2. Por cada cuenta, llenar el JSON con este formato:
   - `fetched`: fecha de hoy (AAAA-MM-DD, hora Colombia). El tablero muestra hasta ayer.
   - `daily`: nivel `ad_account`, campos `amount_spent` y `actions:onsite_conversion.messaging_conversation_started_7d`, `time_increment` "1", desde el día 1 del mes de ayer hasta ayer. Cada fila `{"date","spend","chats"}` (días sin fila = 0).
   - `ads`: nivel `ad`, `time_range` del día 1 del mes de ayer hasta ayer, campos `name, amount_spent, actions:onsite_conversion.messaging_conversation_started_7d, effective_status`, filtro `amount_spent > 20000`, orden `amount_spent_descending`, límite 12. Cada fila `{"name","status","spend","chats"}`.
   - `budgets`: lo que está prendido hoy. Campañas ACTIVE con `daily_budget` (CBO) → `{"campaign", "adset": null, "daily_budget"}`. Para campañas sin `daily_budget` (ABO), los conjuntos ACTIVE con `daily_budget` → `{"campaign", "adset", "daily_budget"}`.
3. `python3 -I scripts/build.py` → escribe `public/data.json` y `dist/tablero-un-archivo.html`.
4. Publicar:
   - Artifact de Claude `5AtbdTpSntkJczJCU5gqEZ` (público): `publish_files` con `dist/tablero-un-archivo.html` como `index.html`, `shared_live: "public"`, `artifact_title` igual al actual.
   - Netlify (`trafico-laser-operate`, site id `647b2385-7b03-4605-898d-e3a08f698370`), solo si la cuenta tiene créditos: `deploy-site` del MCP de Netlify y correr el comando que devuelve dentro de esta carpeta. La contraseña está en la variable `DASH_PASSWORD` del sitio.
5. Commit de `raw/` y `public/data.json` en la rama de trabajo.

Si una cuenta no responde, no publicar con datos a medias: dejar la versión anterior.
