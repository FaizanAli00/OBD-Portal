from django import forms

class SignupForm(forms.Form):
    username = forms.CharField(max_length=150)
    email = forms.EmailField(max_length=254)
    password = forms.CharField(widget=forms.PasswordInput)
    role = forms.CharField(max_length=50)


class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)


class MechanicProfileForm(forms.Form):
    years_experience = forms.IntegerField(min_value=0)


class CarForm(forms.Form):
    reg_no = forms.CharField(max_length=20)
    car_maker = forms.CharField(max_length=100)
    car_name = forms.CharField(max_length=100)
    car_model = forms.CharField(max_length=100)
    year = forms.IntegerField(required=False)
    mechanic_email = forms.EmailField()   
