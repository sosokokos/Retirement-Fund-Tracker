// main.js - starts the Vue app and loads the global styles
// First script the browser runs (see index.html), mounts App.vue
import { createApp } from 'vue'
import App from './App.vue'
import './styles.css'

createApp(App).mount('#app')
