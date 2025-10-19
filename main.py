from fastapi import FastAPI,Path, HTTPException,Query
from fastapi.responses import JSONResponse
import json
from pydantic import BaseModel, Field,computed_field
from typing import Annotated,Literal,Optional

app = FastAPI()   

class patient(BaseModel):        # created a model for patient using pydantic BaseModel
    
    id:Annotated[str, Field(..., description="The unique ID of the patient", example="P001")]    # this all for data validation and documentation purpose
    name:Annotated[str, Field(..., description="Full name of the patient", example="John Doe")]
    city:Annotated[str, Field(..., description="City where the patient resides", example="New York")]
    age:Annotated[int, Field(..., description="Age of the patient", example=30)]
    gender:Annotated[Literal['Male', 'Female', 'Other'], Field(..., description="Gender of the patient", example="Male")]
    height:Annotated[float, Field(..., gt = 0, description="Height of the patient in mtrs", example=175.5)]
    weight:Annotated[float, Field(..., gt = 0, description="Weight of the patient in kgs", example=70.2)]

@computed_field
@property
def bmi(self) -> float:        # actually we are calculating bmi and verdict like this only not the above way
    bmi = self.weight / (self.height ** 2)
    return round(bmi, 2)
@computed_field
@property
def verdict(self) -> str:      # to give verdict based on bmi
    if self.bmi < 18.5:
        return "Underweight"
    elif self.bmi < 25:
        return "Normal weight"
    elif self.bmi < 30:
        return "Overweight"
    else:
        return "Obesity"
    

class patientUpdate(BaseModel):       # creted another pydantic for put method to update the patient record
    name:Annotated[Optional[str], Field(default=None)] 
    city:Annotated[Optional[str], Field(default=None)]
    age:Annotated[Optional[int], Field(default=None, gt = 0)]
    gender:Annotated[Optional[Literal['Male', 'Female', 'Other']], Field(default=None)]
    height:Annotated[Optional[float], Field(default=None, gt = 0)]
    weight:Annotated[Optional[float], Field(default=None, gt = 0)]

def load_data():    # created one object which is app name (1st endpoints created here)
    with open("patients.json", "r") as f:    # to read the data from json file
        data = json.load(f)
    return data

def save_data(data):
    with open("patients.json", "w") as f:    # to write the data into json file
        json.dump(data, f)



@app.get("/")     # for defining the endpoints (route create here with @symbol and get is the method)
def hello():
    return {"message": "Patient Management System API"}  
@app.get("/intro")                   
def intro():                                            
    return {"message": "A fully functional API to manage your patient records "}

@app.get("/view")  
def view():
    data = load_data()      
    return data

@app.get("/patient/{patient_id}") # path parameter is used when you want to specify a particular resource
def view_patient(patient_id: str = Path(..., description="The ID of the patient in the DB", example ="P001")):  #path parameter is for specifying which the id of the patient you want to see
    data = load_data()  

    if patient_id in data:
        return data[patient_id]
    
    raise HTTPException(status_code=404, detail="Patient not found")  

@app.get('/sort')      #Using query parameters to sort the patients based on height, weight or age
def sort_patients(
    sort_by: str = Query(..., description='Sort on the basis of height, weight or age'),
    order: str = Query('asc', description='Sort in asc or desc order')
):
    valid_fields = ['height', 'weight', 'age']

    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'Invalid field select from {valid_fields}')

    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail='Invalid order! Choose "asc" or "desc"')

    data = load_data()
    sort_order = True if order == 'desc' else False

    sorted_data = sorted(data.values(), key=lambda x: x.get(sort_by, 0), reverse =sort_order)
    return sorted_data

 # to add new patient record
@app.post("/create")
def create_patient(patient: patient):   # here patient is the pydantic object of the model created above

    # load existing data
    data = load_data()

     # check if patient with same ID already exists
    if patient.id in data:
        raise HTTPException(status_code=400, detail="Patient with this ID already exists")
    
    
    # add new patient to th database 
    data[patient.id] = patient.model_dump(exclude={'id'})


    # save updated data back to the file
    save_data(data)
    return JSONResponse(status_code=201, content={"message": "Patient record created successfully"})


@app.put('/edit/{patient_id}')
def update_patient(patient_id: str, patient_update: patientUpdate):

    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')

    existing_patient_info = data[patient_id]
    updated_patient_info = patient_update.model_dump(exclude_unset=True)

    for key, value in updated_patient_info.items():
        existing_patient_info[key] = value

    # existing_patient_info -> pydantic object -> updated bmi + verdict
    existing_patient_info['id'] = patient_id
    patient_pydantic_obj = patient(**existing_patient_info)
    # -> pydantic object -> dict
    existing_patient_info = patient_pydantic_obj.model_dump(exclude='id')

    # add this dict to data
    data[patient_id] = existing_patient_info

    # save data
    save_data(data)
    return JSONResponse(status_code=200, content={"message": "Patient record updated successfully"})
    
@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str):

    # load data
        data = load_data()

        if patient_id not in data:
            raise HTTPException(status_code=404, detail='Patient not found')

        # delete the patient record
        del data[patient_id]

        # save data
        save_data(data)
        return JSONResponse(status_code=200, content={"message": "Patient record deleted successfully"})

    