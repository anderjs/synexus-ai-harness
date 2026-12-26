<script setup lang="ts">
import { FlexRender } from '@tanstack/vue-table'
import { RefreshCw, ArrowUpDown, ChevronRight } from 'lucide-vue-next'
import State from '@/shared/components/State.vue'
import TaskSheet from './TaskSheet.vue'
import { useTasks } from '@/modules/tasks/composables/use-tasks'
const { search, status, priority, selected, open, draft, result, priorities, rows, table } = useTasks()
</script>
<template>
  <div class="heading">
    <div>
      <h1>Tasks</h1>
      <p>ClickUp workspace queue</p>
    </div>
    <button class="outline" @click="result.refetch()"><RefreshCw />Refresh</button>
  </div>
  <div class="filters">
    <input aria-label="Search tasks" placeholder="Search tasks…" v-model="search" />
    <form @submit.prevent="status = draft">
      <input aria-label="Status" placeholder="Status · press Enter" v-model="draft" />
    </form>
    <select aria-label="Priority" v-model="priority">
      <option value="">All priorities</option>
      <option v-for="p in priorities" :key="String(p)">{{ p }}</option>
    </select>
    <details>
      <summary>Columns</summary>
      <div class="panel">
        <label v-for="c in table.getAllLeafColumns().filter((c) => c.getCanHide())" :key="c.id"
          ><input type="checkbox" :checked="c.getIsVisible()" @change="c.toggleVisibility()" />{{
            c.columnDef.header
          }}</label
        >
      </div>
    </details>
  </div>
  <section class="panel">
    <State
      :loading="result.isPending.value"
      :error="result.error.value"
      :empty="rows.length ? '' : 'No matching tasks'"
    >
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th v-for="h in table.getHeaderGroups()[0]?.headers" :key="h.id">
                <button v-if="h.column.getCanSort()" @click="h.column.toggleSorting()">
                  {{ h.column.columnDef.header }}
                  <ArrowUpDown /></button
                ><span v-else>{{ h.column.columnDef.header }}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in table.getRowModel().rows" :key="r.id">
              <td v-for="c in r.getVisibleCells()" :key="c.id">
                <button v-if="c.column.id === 'actions'" @click="selected = r.original.id">
                  Details
                  <ChevronRight /></button
                ><template v-else-if="!c.getValue()">—</template>
                <FlexRender v-else :render="c.column.columnDef.cell" :props="c.getContext()" />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="pagination">
        <button :disabled="!table.getCanPreviousPage()" @click="table.previousPage()">Previous</button
        >{{ table.getState().pagination.pageIndex + 1 }} / {{ table.getPageCount()
        }}<button :disabled="!table.getCanNextPage()" @click="table.nextPage()">Next</button>
      </div>
    </State>
  </section>
  <RouterLink v-if="result.error.value" to="/settings#clickup">Check ClickUp connection →</RouterLink>
  <TaskSheet v-if="selected" :key="selected" :id="selected" v-model="open" />
</template>
