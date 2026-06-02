#!/bin/bash
# enable next line for debugging purpose
# set -x

############################################
# Command line handling
############################################

# first parameter is a path to the graph xml
graphXmlPath="/media/fernando/Expansion/B_gpt_varios_archivos.xml"

# second parameter is a path to a parameter file
parameterFilePath="/media/fernando/Expansion/B_gpt_varios_archivos.par"

# use third parameter for path to source products
sourceDirectory1="/media/fernando/Expansion/VIIRS/2012/chl"
sourceDirectory2="/media/fernando/Expansion/VIIRS/2012/sst"

# use fourth parameter for path to target products
targetDirectory="/media/fernando/E/VIIRS_2012_gpt"
#"/media/fernando/Expansion/VIIRS/2012/gpt"

# the fifth parameter is a file prefix for the target product name, typically indicating the type of processing
targetFilePrefix="Proy"


############################################
# Helper functions
############################################

removeExtension() {
    file="$1"
    echo "$(echo "$file" | sed -r 's/\.[^\.]*$//')"
}


############################################
# Main processing
############################################

# Create the target directory
mkdir -p "${targetDirectory}"

# the d option limits the elemeents to loop over to directories. Remove it, if you want to use files.
# Armo un array para chl y sst donde esten todos los archivos ordenados. La posicion en el array para una
# fecha especifica debe coincidir en ambaas variables

filechl=()
for F in $(ls -1d "${sourceDirectory1}"/*.nc); do
  filechl+=("$F")
done

filesst=()
for F in $(ls -1d "${sourceDirectory2}"/*.nc); do
  filesst+=("$F")
done

# echo ${filechl[@]}
# echo ${filesst[@]}

# En cada paso se corre la linea de comando para cada par de archivos chl-sst
# ** notar que en la linea 76 "cut| -d "L" -f1" estoy diciendo que corto el nombre del archivo
# en la primera "L". Si el nombre el archivo se modifica, tambien hay que modificar esta linea.

for ((i=0; i<${#filechl[@]}; i++)); do
  targetFile="${targetDirectory}/${targetFilePrefix}_$(removeExtension "$(basename ${filechl[$i]}|cut -d "L" -f1)").nc" # leer **
  echo "

  Procesando $((i+1)) de ${#filechl[@]}

  "
  sh /home/fernando/esa-snap/bin/gpt ${graphXmlPath} -p ${parameterFilePath} -Pfilechl=${filechl[$i]} -Pfilesst=${filesst[$i]} -Pofile=${targetFile}
done
