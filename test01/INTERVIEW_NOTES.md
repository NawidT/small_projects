# NexLoan Interview Notes

## Nouns

Users have names and items they loan or hold
Items can be loaned

Loan is an item owned by someone for a date
Hold is an item that could be loaned if someone checks it out

Users (id, name)

Items (id, name, totalcount, holds, loans, availablecount)

Loans (id, userid, itemid, quantity, startdate, enddate)

Holds (id, userid, itemid, quantity)


## SSSD

for a normal checkout : 
user creates a checkout
check if availablecount > quantity asked or 
item held has hold-quanitty >= quantity
add a row to Loans, rsmove from Holds if doable
once returned, then remove from Loans

for a hold: 
add an row onto the Holds table
within the backend, create a timer with callback to call API /remove-hold
at a hold remove event (checkout, timer)
when hold is callback from timer, remove row from DB

for a return:
remove from loans table and update Items table

## API

external endpoints
/checkout removes any hold, then checks /can-checkout then adds row and then updates Items
/return checks if loan exists, then removes the loan and then updates Items
/create-hold checks /can-checkout, then create a hold
/remove-hold checks if hold, remove row
/my-loans returns all my loans


internal endpoints
/can-checkout checks Loans and Items to validate if a loan can be done



## Key Points

## Follow-Up Questions

## Action Items

## Additional Notes
