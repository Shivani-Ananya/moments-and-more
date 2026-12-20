import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
 plugins:[react()],
 server:{
  // Forward same-origin browser requests to the backend started by npm run dev.
  proxy:{'/api':{target:`http://127.0.0.1:${process.env.MOMENTS_API_PORT || 8000}`,changeOrigin:false}}
 }
});
