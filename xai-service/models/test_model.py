import pickle

print("START LOADING MODEL")

with open("model.pkl", "rb") as f:
    model = pickle.load(f)

print("MODEL LOADED SUCCESSFULLY")
print(type(model))