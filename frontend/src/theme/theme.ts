import { createTheme, type MantineColorsTuple } from '@mantine/core'

const indigo: MantineColorsTuple = [
  '#EDF2FF',
  '#E0E7FF',
  '#C7D2FE',
  '#A5B4FC',
  '#818CF8',
  '#4C6EF5',
  '#4263EB',
  '#3B5BDB',
  '#3451C7',
  '#2F44AE',
]

export const theme = createTheme({
  primaryColor: 'indigo',
  colors: { indigo },
  defaultRadius: 'md',
  fontSizes: { sm: '13px', md: '14px' },
  components: {
    Card: {
      defaultProps: { radius: 'lg', withBorder: true },
    },
    Badge: {
      defaultProps: { radius: 'xl' },
    },
    Button: {
      defaultProps: { radius: 'md' },
    },
  },
})
