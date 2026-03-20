# Figure 4: Service Abbreviation Mappings

This table provides the mapping between the abbreviated node labels used in the microservice dependency graph (Figure 4) and their corresponding full service names and operations.

| Abbreviation | Microservice Name | Operation / Method |
| :--- | :--- | :--- |
| **B.GET** | ts-basic-service | GET |
| **B.querSt** | ts-basic-service | queryForStationId |
| **B.querTr** | ts-basic-service | queryForTravel |
| **C.retr** | ts-config-service | retrieve |
| **O.calcS** | ts-order-service | calculateSoldTicket |
| **O.getTD** | ts-order-service | getTicketListByDateAndTripId |
| **P.quer** | ts-price-service | query |
| **R.querId** | ts-route-service | queryById |
| **S.GET** | ts-seat-service | GET |
| **S.POST** | ts-seat-service | POST |
| **S.getLT** | ts-seat-service | getLeftTicketOfInterval |
| **St.querS** | ts-station-service | queryForStation |
| **TI.GET** | ts-ticketinfo-service | GET |
| **T.GET** | ts-travel-service | GET |
| **TI.POST** | ts-ticketinfo-service | POST |
| **T.POST** | ts-travel-service | POST |
| **T.getRT** | ts-travel-service | getRouteByTripId |
| **T.getTT** | ts-travel-service | getTrainTypeByTripId |
| **TI.querS** | ts-ticketinfo-service | queryForStationId |
| **TI.querT** | ts-ticketinfo-service | queryForTravel |
| **T.querI** | ts-travel-service | queryInfo |
| **Tr.retr** | ts-train-service | retrieve |