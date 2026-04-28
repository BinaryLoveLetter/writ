import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
import Novels from '../views/Novels.vue'
import NovelDetail from '../views/NovelDetail.vue'
import Characters from '../views/Characters.vue'
import References from '../views/References.vue'
import Editor from '../views/Editor.vue'
import CustomAPI from '../views/CustomAPI.vue'
import DatabaseManager from '../views/DatabaseManager.vue'
import Help from '../views/Help.vue'

const routes = [
  { path: '/', component: Dashboard },
  { path: '/novels', component: Novels },
  { path: '/novels/:id', component: NovelDetail },
  { path: '/characters', component: Characters },
  { path: '/references', component: References },
  { path: '/editor', component: Editor },
  { path: '/custom-api', component: CustomAPI },
  { path: '/database', component: DatabaseManager },
  { path: '/help', component: Help }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
