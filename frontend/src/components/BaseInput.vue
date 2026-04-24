<script setup lang="ts">
import { computed, useId } from 'vue'

interface Props {
  modelValue?: string | number
  type?: 'text' | 'email' | 'password' | 'number' | 'tel' | 'url'
  placeholder?: string
  label?: string
  error?: string
  hint?: string
  disabled?: boolean
  readonly?: boolean
  required?: boolean
  autocomplete?: string
  inputId?: string
}

const props = withDefaults(defineProps<Props>(), {
  modelValue: '',
  type: 'text',
  placeholder: '',
  disabled: false,
  readonly: false,
  required: false,
  autocomplete: 'off',
})

const emit = defineEmits<{
  'update:modelValue': [value: string | number]
  blur: [event: FocusEvent]
  focus: [event: FocusEvent]
}>()

const generatedId = useId()
const fieldId = computed(() => props.inputId || `field-${generatedId}`)

const inputValue = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})
</script>

<template>
  <label
    :for="fieldId"
    :class="[
      'base-input',
      {
        'base-input--error': error,
        'base-input--disabled': disabled,
      },
    ]"
  >
    <span v-if="label" class="base-input__label">
      {{ label }}
      <span v-if="required" class="base-input__required">*</span>
    </span>

    <span class="base-input__wrapper">
      <span v-if="$slots.prefix" class="base-input__slot base-input__slot--prefix">
        <slot name="prefix" />
      </span>

      <input
        :id="fieldId"
        v-model="inputValue"
        :type="type"
        :placeholder="placeholder"
        :disabled="disabled"
        :readonly="readonly"
        :required="required"
        :autocomplete="autocomplete"
        :class="[
          'base-input__field',
          {
            'base-input__field--with-prefix': $slots.prefix,
            'base-input__field--with-suffix': $slots.suffix,
          },
        ]"
        @blur="$emit('blur', $event)"
        @focus="$emit('focus', $event)"
      />

      <span v-if="$slots.suffix" class="base-input__slot base-input__slot--suffix">
        <slot name="suffix" />
      </span>
    </span>

    <span v-if="error" class="base-input__message base-input__message--error">{{ error }}</span>
    <span v-else-if="hint" class="base-input__message">{{ hint }}</span>
  </label>
</template>

<style scoped>
.base-input {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.base-input__label {
  color: var(--text-secondary);
  font-size: var(--text-sm);
  font-weight: 600;
}

.base-input__required {
  margin-left: 0.2rem;
  color: color-mix(in oklab, var(--danger) 82%, white);
}

.base-input__wrapper {
  position: relative;
  display: block;
}

.base-input__field {
  width: 100%;
  min-height: 3rem;
  padding: 0.85rem 1rem;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 72%, black);
  color: var(--text-primary);
  transition:
    border-color var(--duration-normal) var(--ease-out),
    background var(--duration-normal) var(--ease-out),
    box-shadow var(--duration-normal) var(--ease-out);
}

.base-input__field::placeholder {
  color: var(--text-soft);
}

.base-input__field:hover:not(:disabled) {
  border-color: var(--border-strong);
}

.base-input__field:focus {
  outline: none;
  border-color: color-mix(in oklab, var(--brand-gold) 56%, white);
  box-shadow: var(--focus-ring);
}

.base-input__field:disabled {
  opacity: 0.56;
}

.base-input__field--with-prefix {
  padding-left: 2.8rem;
}

.base-input__field--with-suffix {
  padding-right: 2.8rem;
}

.base-input__slot {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-muted);
  font-size: var(--text-sm);
  pointer-events: none;
}

.base-input__slot--prefix {
  left: 1rem;
}

.base-input__slot--suffix {
  right: 1rem;
}

.base-input__message {
  color: var(--text-soft);
  font-size: var(--text-xs);
}

.base-input__message--error {
  color: color-mix(in oklab, var(--danger) 80%, white);
}

.base-input--error .base-input__field {
  border-color: color-mix(in oklab, var(--danger) 52%, transparent);
}

.base-input--error .base-input__field:focus {
  box-shadow: 0 0 0 3px color-mix(in oklab, var(--danger) 18%, transparent);
}

.base-input--disabled {
  opacity: 0.72;
}
</style>
