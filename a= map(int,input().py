isbn=int(input())

if len(str(isbn))==10:
  print("lets check if harry will succeded")
  i=10
  sum=0
  while isbn != 0:
    s=isbn%10
    sum+=s*i
    isbn=isbn//10
    i-=i

  if sum%11==0:
    print("legal")
  else:
    print("legal")

else:
  print("invalid isbn number harry failed")

