from django.db import models

class SignupUser(models.Model):
    email = models.EmailField(primary_key=True, max_length=254)
    username = models.CharField(max_length=150)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=50)

    class Meta:
        db_table = 'users_signup'   
        managed = False             

    def __str__(self):
        return f"{self.username} ({self.email})"

class Mechanic(models.Model):
    email = models.EmailField(primary_key=True, max_length=254)
    username = models.CharField(max_length=150)
    years_experience = models.IntegerField()
    cars_attached = models.IntegerField()
    available = models.BooleanField()

    class Meta:
        db_table = 'mechanics'
        managed = False   

    def __str__(self):
        return f"{self.username} ({self.email})"


class Car(models.Model):
    reg_no = models.CharField(primary_key=True, max_length=20)
    email = models.CharField(max_length=254)           
    mechanic_email = models.CharField(max_length=254)  
    car_maker = models.CharField(max_length=100)
    car_name = models.CharField(max_length=100)
    car_model = models.CharField(max_length=100)
    year = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = 'cars'
        managed = False

    def __str__(self):
        return f"{self.car_maker} {self.car_name} ({self.reg_no})"

class LiveData(models.Model):
    reg_no = models.CharField(primary_key=True, max_length=20)
    owner_email = models.EmailField(max_length=254)
    mechanic_email = models.EmailField(max_length=254)
    temperature = models.FloatField()
    fuel_level = models.FloatField()
    battery = models.FloatField()
    rpms = models.IntegerField()

    class Meta:
        db_table = 'live_data'
        managed = False   

    def __str__(self):
        return f"Live data for {self.reg_no}"
    

class DriverQuery(models.Model):
    id = models.AutoField(primary_key=True)
    user_email = models.EmailField()
    reg_no = models.CharField(max_length=30)
    query = models.TextField()
    ai_response = models.TextField()
    created_at = models.DateTimeField()

    class Meta:
        db_table = 'driver_queries'
        managed = False

