from django import forms
from accounts.models import User


class TransferForm(forms.Form):
    retailer = forms.ModelChoiceField(queryset=User.objects.filter(role='RETAILER', is_verified=True, is_active=True))


from django import forms
from .models import SuspiciousReport


class ReportForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={'tabindex': '-1', 'autocomplete': 'off'}))  # honeypot

    class Meta:
        model = SuspiciousReport
        fields = ['serial', 'reason', 'details', 'where_bought', 'contact']
        widgets = {'details': forms.Textarea(attrs={'rows': 5, 'maxlength': 1500})}

    def clean_serial(self):
        return self.cleaned_data['serial'].strip().upper()

    def clean_details(self):
        text = self.cleaned_data['details'].strip()
        if len(text) < 10:
            raise forms.ValidationError('Please describe what looked wrong (at least a sentence).')
        return text

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise forms.ValidationError('Spam detected.')
        return ''
