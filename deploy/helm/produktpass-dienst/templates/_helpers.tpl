{{- define "produktpass.name" -}}{{ .Chart.Name }}{{- end -}}
{{- define "produktpass.labels" -}}
app.kubernetes.io/name: {{ include "produktpass.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}
{{- define "produktpass.selector" -}}
app.kubernetes.io/name: {{ include "produktpass.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
