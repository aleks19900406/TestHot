import pandas as pd
import numpy as np
df1=pd.read_excel('ATAG-ASKO-TFT-Matrix-Magna.xlsx')
df2=pd.read_excel('ATAG-ASKO-TFT-Matrix_strings_V056.xlsx')



comparison_values = df1.values == df2.values
rows,cols=np.where(comparison_values==False)
f = open("Excel_diff.txt", "w")
f.writelines('(rows, columns) text old file --> text new file   new file \n')
for index,item in enumerate(zip(rows,cols)):
    df1.iloc[item[0], item[1]] = '{} --> {}'.format(df1.iloc[item[0], item[1]],df2.iloc[item[0], item[1]])
    #print(item,df1.iloc[item[0], item[1]],df2.iloc[item[0], item[1]])
    f.writelines(f" {item} {df1.iloc[item[0], item[1]]} {df2.iloc[item[0], item[1]]} \n")
    print(rows[index],df1.values[index][0])
f.close()
df1.to_excel('Excel_diff.xlsx',index=False,header=True)