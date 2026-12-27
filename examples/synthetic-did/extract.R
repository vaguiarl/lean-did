# Decode the pinned R archive and export exact integer multiples of 2^-52 for exact sums.
# The diagnostics are computed separately in Rust. No estimation packages are needed.
e <- new.env()
stopifnot(identical(load("mpdta.rda", envir=e), "mpdta"))
d <- e$mpdta
stopifnot(nrow(d)==2500, !anyNA(d), length(unique(d$countyreal))==500,
          all(table(d$countyreal,d$year)==1), all(d$treat==(d$first.treat!=0)),
          all(tapply(d$first.treat,d$countyreal,function(x) length(unique(x)))==1))
n <- d$lemp * 2^52
stopifnot(all(n == floor(n)), all(n < 2^62))
writeLines(c("county,year,first_treat,lemp_times_2pow52",
             sprintf("%.0f,%.0f,%.0f,%.0f",d$countyreal,d$year,d$first.treat,n)), "panel.csv")
stopifnot(identical(sort(unique(as.integer(d$year))), 2003:2007),
          identical(sort(unique(as.integer(d$first.treat))), c(0L,2004L,2006L,2007L)))
roundtrip <- read.csv("panel.csv", colClasses=c(rep("numeric",3), "character"))
# Large decimal integers can lose one ulp in an ordinary R string conversion.
# Each of the two short decimal fields and the product by 10^8 are exact.
v <- roundtrip$lemp_times_2pow52
cut <- nchar(v) - 8L
restored <- as.numeric(substr(v,1L,cut)) * 1e8 + as.numeric(substring(v,cut + 1L))
stopifnot(identical(restored / 2^52, as.numeric(d$lemp)))
