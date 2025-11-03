from fastapi import FastAPI
from return_items import router as return_items_router

app = FastAPI()

# Include the return_items router

app.include_router(return_items_router)




