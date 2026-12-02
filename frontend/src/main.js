// main.js - starts the Vue app and loads the global styles.
// Where it fits: the first script the browser runs (see index.html); it mounts App.vue.
import { createApp } from 'vue'
import App from './App.vue'
import './styles.css'

createApp(App).mount('#app')
