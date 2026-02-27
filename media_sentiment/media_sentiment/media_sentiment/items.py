import scrapy


class ArticleItem(scrapy.Item):
    source_key = scrapy.Field()      
    source = scrapy.Field()           
    url = scrapy.Field()             
    title = scrapy.Field()           
    date = scrapy.Field()            
    body = scrapy.Field()            
    snippet = scrapy.Field()         
    keywords_matched = scrapy.Field() 
    sentiment = scrapy.Field()       

