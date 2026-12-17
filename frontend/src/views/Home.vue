<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Button, Drawer, Modal } from 'ant-design-vue'
import StudentForm from '../components/StudentForm.vue'
import ProfileCard from '../components/ProfileCard.vue'
import QuestionRound from '../components/QuestionRound.vue'
import DirectionPicker from '../components/DirectionPicker.vue'
import JobCard from '../components/JobCard.vue'
import PreparationPanel from '../components/PreparationPanel.vue'
import { today, useConsultation } from '../composables/useConsultation'
import type { Recommendation, Student } from '../types'

const { step, furthest, go, student, saved, pending, error, files, attach, removeFile, review,
  directions, selectedDirections, recommendations, selectedJob, preparation, answers, question, answer,
  revise, save, reset, analyze, confirmProfile, search, confirmPlace, prepare, ask, restartNeeds } = useConsultation()
const steps = ['基础资料', '求职需求', '职业方向', '岗位比较', '投递准备']
const editing = ref(false)
const querying = ref<Recommendation>()
const active = ref(0)
const session = ref(0)
const job = computed(() => recommendations.value[active.value])
const picker = ref<HTMLInputElement>()
const needs = computed(() => [
  { title: '这次求职，你最看重什么？', multiple: true,
    options: ['找专业相关的实习，积累项目经验', '做兼职赚取收入', '为毕业求职做准备', '探索适合自己的方向'] },
  { title: '你希望什么时候工作？',
    options: ['本学期，每周最多到岗 3 天', '寒假期间', '暑假期间', '时间灵活，可以协商',
      ...(saved.value.until >= today() && saved.value.timetable ? ['使用本学期课表 · ' + saved.value.timetable] : [])] },
  { title: '你希望在哪里工作？', options: ['学校附近，优先考虑通勤方便', '只考虑线上', '城市不限'] }
])
const followup = computed(() => {
  const title = review.value?.question || ''
  const options = /项目|经历|实践/.test(title) ? ['做过课程作业，暂无项目经历','目前没有相关经历'] :
    /通勤|出发/.test(title) ? ['从学校出发','从住处出发，暂不估算通勤'] :
    /天数|出勤|到岗/.test(title) ? ['每周最多 3 天','每周可到岗 5 天','可协商'] : []
  return [{ title, options }]
})
const jobQuestions = [{title:'想进一步核实什么？', options:['这个岗位为什么适合我？','出勤和通勤符合我的要求吗？','投递前有哪些信息需要向招聘方确认？']}]
function submitNeeds(values: string[]) {
  const labels = ['求职目标（首项优先）','可用时间','地点与偏好']
  analyze(values.map((v,i) => v ? labels[i] + '：' + v : '').filter(Boolean))
}
function submitFollowup(values: string[]) {
  analyze(values[0] ? [followup.value[0].title + ' ' + values[0]] : [], true)
}
function selectFiles() {
  if (!picker.value?.files) return
  attach(Array.from(picker.value.files))
  picker.value.value = ''
}
function restart(clear = false) {
  Modal.confirm({ title: clear ? '清除本机资料并重新开始？' : '开始新的求职分析？',
    content: clear ? '已保存的资料和本次结果都会清除。' : '仅保留已保存的资料，本次条件和结果将清空。',
    okText: '确认', cancelText: '取消', onOk: () => { reset(clear); session.value++ } })
}
function edit(value: Student) {
  if (revise(value)) editing.value = false
}
function openQuestion(item: Recommendation) {
  question.value = answer.value = error.value = ''
  querying.value = item
}
function submitQuestion(values: string[]) {
  if (values[0] && querying.value) ask(querying.value, values[0])
  else querying.value = undefined
}
watch(recommendations, () => { active.value = 0 })
watch([step, review], () => window.scrollTo(0,0))
</script>

<template>
  <header><div class="row shell">
    <div class="brand"><img src="/icon.svg" alt="" width="33" />职引 <span>UniCareer</span></div>
    <Button :disabled="!!pending" @click="restart()">＋ 新咨询</Button>
  </div></header>
  <main class="shell" :key="session">
    <nav aria-label="求职进度">
      <button v-for="(title,i) in steps" :key="title" :aria-current="step === i+1 ? 'step' : undefined"
        :disabled="!!pending || i+1 > furthest || (step === 1 && i > 0)" @click="go(i+1)">
        <span>{{ i+1 < step ? '✓' : i+1 }}</span>{{ title }}
      </button>
    </nav>
    <section v-if="step === 1" class="paper intro">
      <aside>
        <h1>完善基础资料</h1>
        <p>从你的专业与经历出发，<br>找到适合自己的实习或兼职。</p>
        <img src="../campus.svg" alt="" />
      </aside>
      <div class="entry">
        <div class="row"><h2>在校信息</h2><small>带 <em>*</em> 为必填项</small></div>
        <StudentForm :student="student" :session-only="false" :pending="!!pending"
          :can-clear="!!(saved.school || saved.major || saved.timetable || saved.courses.length || saved.skills.length || saved.experience)"
          :timetable="saved.timetable" :until="saved.until" @save="save" @clear="restart(true)">
          <input ref="picker" hidden multiple type="file" accept=".pdf,.jpg,.jpeg,.png,.webp" @change="selectFiles" />
          <button class="upload" type="button" @click="picker?.click()">
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V3m-5 5 5-5 5 5M4 14v6h16v-6"/></svg>
            <span><b>上传资料</b>　简历、历史课程或课表<small>支持 PDF 和图片，每份不超过 8 MB</small></span>
          </button>
          <button type="button" v-for="(file,i) in files" :key="i" class="file" @click="removeFile(i)">{{ file.name }} ×</button>
        </StudentForm>
        <small class="note">仅保存基础资料和有效期内的课表摘要。附件在下一步提交后才读取。</small>
      </div>
    </section>
    <section v-else class="paper workspace">
      <div class="heading">
        <h1>{{ steps[step-1] }}</h1>
        <button @click="go(1)" :disabled="!!pending">{{ student.school }} · {{ student.major }}　编辑资料</button>
      </div>
      <template v-if="step === 2">
        <template v-if="!review">
          <p>按实际情况选择。想指定城市、薪资或通勤上限，可以在对应题目中自行填写。</p>
          <button v-for="(f,i) in files" :key="i" class="file" :disabled="!!pending" @click="removeFile(i)">{{ f.name }} ×</button>
          <QuestionRound key="needs" :items="needs" :pending="!!pending" submit-label="提交分析" @submit="submitNeeds"/>
          <small class="note">整组提交后，资料、回答和附件提取的文字会发送给模型。</small>
        </template>
        <template v-else>
          <details v-if="answers.length"><summary>查看本轮回答（{{ answers.length }}）</summary>
            <p v-for="(item,i) in answers" :key="i">{{ item }}</p>
          </details>
          <QuestionRound v-if="!review.ready" key="follow" :items="followup" :first="4" :pending="!!pending"
            submit-label="核对画像" @submit="submitFollowup" />
          <ProfileCard v-else :profile="review.profile" ready :has-draft="false" :pending="!!pending" @edit="editing=true" @confirm="confirmProfile" />
          <Button type="link" :disabled="!!pending" @click="restartNeeds()">重新回答需求问题</Button>
        </template>
      </template>
      <template v-if="step === 3">
        <p>按兴趣多选或填写其他方向，搜索时按需使用校招宝、高德和 Tavily。</p>
        <DirectionPicker :items="directions" :initial="selectedDirections" :pending="!!pending" @search="search" />
      </template>
      <template v-if="step === 4 && job">
        <p>{{ selectedDirections.join('、') }} · 共 {{ recommendations.length }} 条，招聘状态以原文为准。</p>
        <div class="compare">
          <button v-for="(item,i) in recommendations" :key="item.id" :aria-pressed="active===i" :disabled="!!pending" @click="active=i">
            <span><b>{{ item.title }}</b><small>{{ item.company }}</small></span>
            <span>{{ item.salary }}<small>{{ item.attendance || '出勤未公开' }}</small></span>
            <b>{{ item.verdict }}</b>
          </button>
        </div>
        <JobCard :key="job.id" :job="job" active :pending="!!pending" @ask="openQuestion(job)" @prepare="prepare(job)" @place="confirmPlace(job,$event)" />
      </template>
      <template v-if="step === 5 && selectedJob && preparation">
        <PreparationPanel :job="selectedJob" :preparation="preparation" active :pending="!!pending" @ask="openQuestion(selectedJob)" />
      </template>
      <Button v-if="step > 2" type="link" :disabled="!!pending" @click="go(step-1)">返回{{ steps[step-2] }}</Button>
    </section>
    <div v-if="!editing && !querying && (pending || error)" class="feedback" :role="pending ? 'status' : 'alert'">{{ pending || error }}<button v-if="!pending" aria-label="关闭提示" @click="error=''">　×</button></div>
  </main>
  <Drawer v-model:open="editing" title="修改本次画像" width="min(520px,100vw)" destroy-on-close>
    <StudentForm :student="student" session-only :pending="!!pending" timetable="" until="" @save="edit" />
    <p v-if="error" role="alert">{{ error }}</p>
  </Drawer>
  <Modal :open="!!querying" :title="querying?.title" :footer="null" :closable="!pending" :mask-closable="!pending" :keyboard="!pending"
    destroy-on-close @cancel="querying=undefined; error=''">
    <QuestionRound :items="jobQuestions" submit-label="核实岗位" :pending="!!pending" @submit="submitQuestion" />
    <p v-if="pending || error">{{ pending || error }}</p>
    <article v-if="answer"><b>{{ question }}</b><p>{{ answer }}</p></article>
  </Modal>
</template>
