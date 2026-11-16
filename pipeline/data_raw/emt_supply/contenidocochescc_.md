**

## Informacion sobre el contenido del fichero

**

El fichero de Coches en servicio reales de EMT se publica, aproximadamente, los días 15 de cada mes y a mes vencido.

Se define coche como una unidad logica en servicio que se encuentra en operacion comercial.

La estructura del fichero es la siguiente:

|-------------|-----------------------------------------------------------------------------------------------------|
| Campo       | Tipo de Dato          | Descripcion                                                                 |
|-------------|-----------------------|-----------------------------------------------------------------------------|
| Linea       | String                | Codigo de linea de EMT                                                      |
| FECHASER    | datetime (AAAA-MM-DD) | Fecha a la que corresponde el servicio comercial                            |
| TIPODIAMO   | String                | Tipo de dia, pudiendo ser LAborable, SAbado o FEstivo                       |
| CodFranja   | String                | Numero de franja horaria (hora natural) en la que ha estado activo el coche |
|             |                       | Si el servicio pasa de las 12 de la noche las franjas seran 24, 25, etc     |
| NumCCReal   | String                | Total de coches en la franja                                                |
|-------------|-----------------------|-----------------------------------------------------------------------------|
