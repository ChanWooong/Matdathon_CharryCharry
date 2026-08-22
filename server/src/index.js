import 'dotenv/config';
import app from './app.js';

// Azure App Service가 PORT를 주입하므로 반드시 process.env.PORT를 우선한다.
const PORT = process.env.PORT || 3000;

app.listen(PORT, () => {
  console.log(`[server] listening on http://localhost:${PORT}`);
});
